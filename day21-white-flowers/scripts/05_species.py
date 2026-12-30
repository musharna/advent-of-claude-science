"""Build the locked species table and run list from the label check. One study per species; rules in PREREG.md.
In: labels/part1-4.tsv, dossier/*.runs.tsv. Out: species.tsv, main/runs.tsv (grade OK), extra/runs.tsv (WEAK, UNVERIFIED).
Run: python3 -I scripts/05_species.py   (from day21-white)"""
import collections, csv, os
FAMILY = {'Onobrychis': 'Fabaceae', 'Clitoria': 'Fabaceae', 'Vicia': 'Fabaceae', 'Brassica': 'Brassicaceae', 'Raphanus': 'Brassicaceae',
          'Orychophragmus': 'Brassicaceae', 'Matthiola': 'Brassicaceae', 'Lobularia': 'Brassicaceae', 'Parrya': 'Brassicaceae',
          'Solanum': 'Solanaceae', 'Nicotiana': 'Solanaceae', 'Rhododendron': 'Ericaceae', 'Glossodia': 'Orchidaceae',
          'Cymbidium': 'Orchidaceae', 'Dendrobium': 'Orchidaceae', 'Prunus': 'Rosaceae', 'Rosa': 'Rosaceae', 'Fragaria': 'Rosaceae',
          'Aquilegia': 'Ranunculaceae', 'Clematis': 'Ranunculaceae', 'Hepatica': 'Ranunculaceae', 'Euphorbia': 'Euphorbiaceae',
          'Platycodon': 'Campanulaceae', 'Iris': 'Iridaceae', 'Gossypium': 'Malvaceae', 'Alcea': 'Malvaceae', 'Nelumbo': 'Nelumbonaceae',
          'Cornus': 'Cornaceae', 'Chrysanthemum': 'Asteraceae', 'Macadamia': 'Proteaceae', 'Scutellaria': 'Lamiaceae',
          'Verbena': 'Verbenaceae', 'Alpinia': 'Zingiberaceae', 'Kalanchoe': 'Crassulaceae', 'Lycoris': 'Amaryllidaceae',
          'Plumbago': 'Plumbaginaceae', 'Calochortus': 'Liliaceae'}
SEEN = {'PRJNA532349', 'PRJNA1039539', 'PRJNA636502', 'PRJNA771426', 'PRJNA781131', 'PRJNA1334233', 'PRJNA643568', 'PRJNA1094639',
        'PRJNA975329', 'PRJNA62271', 'PRJNA811392', 'PRJNA995224', 'PRJNA1475932', 'PRJNA1015409'}
PRE = {'PRJNA643568', 'PRJNA975329', 'PRJNA1094639', 'PRJNA899604', 'PRJNA676187', 'PRJNA632346', 'PRJNA782763', 'PRJNA1329941',
       'PRJNA1412497', 'PRJDB6630', 'PRJNA979972', 'PRJNA532349'}  # chosen stage is before opening (poinsettia bracts: while coloring)
AUDITED = [  # from fairness/AUDIT.md; stage and color picked by the same rules
    ('PRJNA643568', 'Onobrychis viciifolia', 'OK', 'sport_or_mutant', 'S3, petal longer than calyx, before full bloom (S4)',
     'SRR12130576,SRR12130584,SRR12130585', 'SRR12130580,SRR12130581,SRR12130582'),
    ('PRJNA771426', 'Cymbidium ensifolium', 'OK', 'cultivars', 'open; purple-red taken over red',
     'SRR16348999,SRR16349001,SRR16349004', 'SRR16349010,SRR16349013,SRR16349014'),
    ('PRJNA781131', 'Nicotiana alata', 'OK', 'cultivars', 'open corolla; red taken over purple (a pale pink)',
     'SRR16966198,SRR16966206,SRR16966207', 'SRR16966199,SRR16966200,SRR16966201'),
    ('PRJNA1334233', 'Clitoria ternatea', 'OK', 'cultivars', 'first-day bloom; dark blue',
     'SRR35606897,SRR35606898,SRR35606899', 'SRR35606900,SRR35606901,SRR35606902'),
    ('PRJNA975329', 'Dendrobium nobile', 'WEAK', 'cultivars', 'S2, coloring period, last before opening',
     'SRR24694135,SRR24694136,SRR24694137', 'SRR24694128,SRR24694129,SRR24694130')]
DROP = {'PRJNA1244055': 'no record says which runs are white', 'PRJNA62271': '40-nt reads cannot be read this way; reported as cannot tell'}
FIRST_RUN_PER_POOL = {'PRJNA636502': ('SRR11967389,SRR11967392', 'SRR11967391,SRR11967390')}

rows = [dict(zip(('project', 'species', 'grade', 'related', 'stage', 'white', 'colored'), a)) for a in AUDITED]
for k in range(1, 5):
    for x in csv.DictReader(open(f'labels/part{k}.tsv'), delimiter='\t'):
        w, c = FIRST_RUN_PER_POOL.get(x['project'], (x['white_runs'], x['colored_runs']))
        rows.append(dict(project=x['project'], species=x['species'], grade=x['grade'], related=x['related'].split()[0].strip('(,'),
                         stage=x['stage_rule'][:120], white=w, colored=c))
grade = ['OK', 'WEAK', 'UNVERIFIED', 'BAD']
kin = ['sport_or_mutant', 'sibling', 'natural_morph', 'cultivars']
def order(x):
    n = len(x['white'].split(',')) + len(x['colored'].split(','))
    return (grade.index(x['grade']), x['project'] not in PRE, kin.index(x['related']) if x['related'] in kin else 9, -n,
            int(''.join(ch for ch in x['project'] if ch.isdigit())))
by = collections.defaultdict(list)
for x in rows:
    x['why_out'] = DROP.get(x['project'], 'labels unusable (BAD)' if x['grade'] == 'BAD' else '')
    by[x['species'].replace('Hepatica nobilis var. japonica', 'Hepatica nobilis')].append(x)
runs = {'main': [], 'extra': []}
out = csv.writer(open('species.tsv', 'w'), delimiter='\t', lineterminator='\n')
out.writerow('species project grade set family related before_opening seen_before white_runs colored_runs stage'.split())
for sp in sorted(by):
    ok = sorted((x for x in by[sp] if not x['why_out']), key=order)
    for x in by[sp]:
        s = x['why_out'] or ('another study used' if x is not ok[0] else 'main' if x['grade'] == 'OK' else 'extra')
        fam = FAMILY.get(sp.split()[0], '')
        out.writerow([sp, x['project'], x['grade'], s, fam, x['related'], int(x['project'] in PRE), int(x['project'] in SEEN), x['white'],
                      x['colored'], x['stage'].replace('\t', ' ')])
        if s in runs:
            assert fam, sp
            table = {r['run_accession']: r for r in csv.DictReader(open(f"dossier/{x['project']}.runs.tsv"), delimiter='\t')}
            w, c = x['white'].split(','), x['colored'].split(',')
            assert len(set(w + c)) == len(w + c) and min(len(w), len(c)) >= 2, sp
            used = set()
            for group in (w, c):  # runs that share a sample record count once
                for r in list(group):
                    if table[r]['sample_accession'] in used:
                        group.remove(r)
                        print(f'{sp}: {r} shares a sample record, left out')
                    used.add(table[r]['sample_accession'])
            assert min(len(w), len(c)) >= 2, sp
            for g, rr in (('white', w), ('colored', c)):
                for r in rr:
                    u = table[r]['fastq_ftp'].split(';')
                    u = [z for z in u if z.endswith('_1.fastq.gz')] or [z for z in u if z]
                    runs[s].append([sp.replace(' ', '_'), g, r, r, u[0] if u else 'MISSING'])
for s, rr in runs.items():
    os.makedirs(f'{s}/db', exist_ok=True)
    if not os.path.exists(f'{s}/db/bait.dmnd'):
        os.symlink('../../db/bait.dmnd', f'{s}/db/bait.dmnd')
    open(f'{s}/runs.tsv', 'w').writelines('\t'.join(r) + '\n' for r in rr)
    print(s, len({r[0] for r in rr}), 'species', len(rr), 'runs', [r[2] for r in rr if r[4] == 'MISSING'])
