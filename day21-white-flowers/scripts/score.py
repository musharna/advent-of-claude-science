"""Score white vs colored flowers: is DFR or ANS RNA lower in white? Rules: ../PREREG.md
In: runs table (species, group, label, run), hits/<run>.tsv from diamond (-k 1). Out: one line per species + JSON.
Run: python3 -I score.py <runs.tsv> <hits dir> <out.json> [min identity]"""
import collections, itertools, json, math, os, statistics as st, sys

GENES = ['DFR', 'ANS', 'F3pH']
DECOYS = ['X_PAL', 'X_C4H', 'X_4CL', 'D_FLS', 'D_CCR']
MIN_READS = 10

def load(path, floor):
    genes, back, total = collections.Counter(), collections.Counter(), 0
    for line in open(path):
        _, subject, pid = line.split('\t')[:3]
        kind, name = subject.split('|', 1)
        total += 1
        if kind == 'BG':
            back[name] += 1
        elif kind not in GENES or float(pid) >= floor:
            genes[kind] += 1
    return {'g': genes, 'b': back, 'n': total}

def compare(white, colored, src, key):
    """log2 white/colored, called lower?, mean colored reads"""
    w = [x[src][key] / x['n'] * 1e6 for x in white]
    c = [x[src][key] / x['n'] * 1e6 for x in colored]
    pw = st.mean((x[src][key] + .5) / x['n'] for x in white)
    pc = st.mean((x[src][key] + .5) / x['n'] for x in colored)
    reads = st.mean(x[src][key] for x in colored)
    fold = math.log2(pw / pc)
    return fold, fold <= -2 and max(w) < min(c) and st.mean(c) >= 5 and reads >= MIN_READS, reads

def background(white, colored):
    names = set().union(*[set(x['b']) for x in white + colored])
    res = [compare(white, colored, 'b', k) for k in names]
    res = [r for r in res if r[2] >= MIN_READS]
    return sum(r[1] for r in res), len(res), res

def score(white, colored):
    out = {'genes': {}, 'reverse': {}, 'decoys': {}}
    for k in GENES:
        out['genes'][k] = compare(white, colored, 'g', k)
        out['reverse'][k] = compare(colored, white, 'g', k)
    for k in DECOYS:
        out['decoys'][k] = compare(white, colored, 'g', k)
    low, n, res = background(white, colored)
    rlow, rn, _ = background(colored, white)
    out['background'] = [low, n]
    out['background_reverse'] = [rlow, rn]
    out['matched'] = {}
    for k in ('DFR', 'ANS'):
        reads = out['genes'][k][2]
        near = [r[1] for r in res if reads / 2 <= r[2] <= reads * 2]
        out['matched'][k] = [sum(near), len(near)]
    al, n = white + colored, len(white)
    out['shuffled'] = []
    for ix in itertools.combinations(range(len(al)), n):
        if sum(i < n for i in ix) in (0, n):
            continue
        a, b = [al[i] for i in ix], [al[i] for i in range(len(al)) if i not in ix]
        out['shuffled'].append(sum(compare(a, b, 'g', k)[1] for k in ('DFR', 'ANS')))
    d, a = out['genes']['DFR'], out['genes']['ANS']
    dl, al_ = d[1], a[1]
    readable = d[2] >= MIN_READS and a[2] >= MIN_READS
    out['call'] = ('both' if dl and al_ else 'DFR' if dl else 'ANS' if al_ else 'neither' if readable else 'cannot tell')
    out['readable'] = readable
    return out

if __name__ == '__main__':
    table, hits, dest = sys.argv[1:4]
    floor = float(sys.argv[4]) if len(sys.argv) > 4 else 65
    groups = collections.OrderedDict()
    for line in open(table):
        sp, grp, lab, run = line.rstrip('\n').split('\t')[:4]
        if grp in ('white', 'colored') and os.path.exists(f'{hits}/{run}.tsv'):
            groups.setdefault(sp, {'white': [], 'colored': []})[grp].append(load(f'{hits}/{run}.tsv', floor))
    results = {}
    for sp, g in groups.items():
        if min(len(g['white']), len(g['colored'])) < 2:
            print(f'{sp}: fewer than 2 samples per color, not scored')
            continue
        r = results[sp] = score(g['white'], g['colored'])
        bl, bn = r['background']
        print(f"{sp:28} {len(g['white'])}v{len(g['colored'])} call={r['call']:11} "
              + ' '.join(f"{k} {v[0]:+.1f}{'*' if v[1] else ''} ({v[2]:.0f})" for k, v in r['genes'].items())
              + f" | background {bl}/{bn} = {100 * bl / max(bn, 1):.2f}%"
              + f" | shuffled max {max(r['shuffled']) if r['shuffled'] else 'NA'}")
    json.dump(results, open(dest, 'w'), indent=1)
