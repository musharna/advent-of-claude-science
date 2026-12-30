"""Day 21 result: how often is DFR or ANS RNA lower in white flowers? Rules: ../PREREG.md
In: species.tsv, <set>/runs.tsv, <set>/hits/ (and <set>/deep/hits_4M/ for recounted species). Out: printed report, result_<set>.json.
Run: python3 -I scripts/20_analyze.py main | extra | all | recount   (from day21-white; "recount" lists species that need 4M reads)"""
import collections, csv, importlib.util, json, math, os, random, sys
sp = importlib.util.spec_from_file_location('score', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'score.py'))
S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
FLOOR, GATE = 65, .05

def wilson(k, n, z=1.96):
    if not n:
        return (0, 1)
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d

def tail(ps, k):
    """P(at least k successes) for independent chances ps"""
    dist = [1.0]
    for p in ps:
        dist = [(dist[i] if i < len(dist) else 0) * (1 - p) + (dist[i - 1] * p if i else 0) for i in range(len(dist) + 1)]
    return sum(dist[k:])

def mcnemar(a, b):
    n, k = a + b, max(a, b)
    return min(1, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1

def thin(x, gene, rng):
    y = {'g': collections.Counter(x['g']), 'b': x['b'], 'n': x['n']}
    y['g'][gene] = sum(rng.random() < 1 / 8 for _ in range(x['g'][gene]))
    return y

def load_set(name):
    groups = collections.OrderedDict()
    for line in open(f'{name}/runs.tsv'):
        s, g, _, run = line.rstrip('\n').split('\t')[:4]
        groups.setdefault(s.replace('_', ' '), {'white': [], 'colored': []})[g].append(run)
    data = {}
    for s, g in groups.items():
        deep = all(os.path.exists(f'{name}/deep/hits_4M/{r}.tsv') for r in g['white'] + g['colored'])
        d = f'{name}/deep/hits_4M' if deep else f'{name}/hits'
        missing = [r for r in g['white'] + g['colored'] if not os.path.exists(f'{d}/{r}.tsv')]
        if missing:
            print('NOT COUNTED YET', s, missing)
            continue
        data[s] = {k: [S.load(f'{d}/{r}.tsv', FLOOR) for r in v] for k, v in g.items()} | {'deep': deep}
    return data

def summary(title, names, R):
    use = [s for s in names if R[s]['readable_or_called'] and R[s]['bg'] <= GATE]
    low = [s for s in use if R[s]['call'] in ('DFR', 'ANS', 'both')]
    d = sum(R[s]['call'] == 'DFR' for s in use); a = sum(R[s]['call'] == 'ANS' for s in use); b = sum(R[s]['call'] == 'both' for s in use)
    exp = [R[s]['p_any'] for s in use]
    lo, hi = wilson(len(low), len(use))
    rev = sum(R[s]['rev_any'] for s in use)
    print(f"{title:42} n={len(use):2}  lower {len(low):2} ({100*len(low)/max(len(use),1):.0f}%, {100*lo:.0f}-{100*hi:.0f}%)  DFR {d} ANS {a} both {b} neither {len(use)-len(low)}"
          f"  | expected by background {sum(exp):.2f}, p={tail(exp, len(low)):.1e} | reverse {rev} | DFR vs ANS p={mcnemar(d, a):.2f}")
    return use, low

if __name__ == '__main__':
    what = sys.argv[1]
    meta = {x['species']: x for x in csv.DictReader(open('species.tsv'), delimiter='\t') if x['set'] in ('main', 'extra')}
    data = {}
    for name in (['main', 'extra'] if what in ('all', 'recount') else [what]):
        data.update(load_set(name))
    R, rng = {}, random.Random(21)
    for s, d in data.items():
        r = S.score(d['white'], d['colored'])
        r['bg'] = r['background'][0] / max(r['background'][1], 1)
        r['readable_or_called'] = r['call'] != 'cannot tell'
        p = [(k + .5) / (n + 1) for k, n in r['matched'].values()]
        r['p_any'] = 1 - (1 - p[0]) * (1 - p[1])
        r['rev_any'] = any(r['reverse'][k][1] for k in ('DFR', 'ANS'))
        r['power'] = {k: sum(S.compare([thin(x, k, rng) for x in d['colored']], d['colored'], 'g', k)[1] for _ in range(40)) / 40
                      for k in ('DFR', 'ANS')}
        r['deep'] = d['deep']
        R[s] = r
    if what == 'recount':
        for s, r in R.items():
            if not r['deep'] and any(3 <= r['genes'][k][2] < 10 for k in ('DFR', 'ANS')):
                print(s, meta[s]['set'])
        sys.exit()
    print('species                      seen kin              n    call         DFR           ANS           F3pH          background  neighbors lower   planted found')
    for s, r in sorted(R.items(), key=lambda z: (z[1]['call'], z[0])):
        m, g = meta[s], r['genes']
        f = lambda k: f"{g[k][0]:+5.1f}{'*' if g[k][1] else ' '}({g[k][2]:.0f})"
        print(f"{s:28} {'yes' if m['seen_before'] == '1' else ' no'} {m['related']:16} {len(data[s]['white'])}v{len(data[s]['colored'])}{'d' if r['deep'] else ' '} {r['call']:11}"
              f" {f('DFR'):13} {f('ANS'):13} {f('F3pH'):13} {100*r['bg']:.1f}% rev {100*r['background_reverse'][0]/max(r['background_reverse'][1],1):.1f}%  "
              f"{','.join(k for k, v in r['decoys'].items() if v[1]) or '-':15} {r['power']['DFR']:.2f} {r['power']['ANS']:.2f}")
    ok = [s for s in R if meta[s]['set'] == 'main']
    print()
    use, low = summary('MAIN: grade OK', ok, R)
    if what != 'main':
        summary('all grades', list(R), R)
    summary('OK, background at most 1%', [s for s in ok if R[s]['bg'] <= .01], R)
    summary('OK, not seen before', [s for s in ok if meta[s]['seen_before'] == '0'], R)
    summary('OK, sampled before opening', [s for s in ok if meta[s]['before_opening'] == '1'], R)
    summary('OK, sports, siblings and natural morphs', [s for s in ok if meta[s]['related'] != 'cultivars'], R)
    summary('OK, cultivars', [s for s in ok if meta[s]['related'] == 'cultivars'], R)
    fam = collections.Counter(meta[s]['family'] for s in use)
    if use:
        print(f"one vote per family: {len(fam)} families, {100*sum(1/fam[meta[s]['family']] for s in low)/len(fam):.0f}% lower")
    sh = [x for s in use for x in R[s]['shuffled']]
    print(f"shuffled labels: {sum(x > 0 for x in sh)} of {len(sh)} mixed splits call DFR or ANS")
    print('neighbor steps lower in white:', {k: sum(R[s]['decoys'][k][1] for s in use) for k in S.DECOYS}, 'F3pH', sum(R[s]['genes']['F3pH'][1] for s in use), f'of {len(use)}')
    print('left out:', {s: ('background %.1f%%' % (100 * R[s]['bg']) if R[s]['readable_or_called'] else 'cannot tell') for s in ok if s not in use})
    json.dump(R, open(f'result_{what}.json', 'w'), indent=1)
