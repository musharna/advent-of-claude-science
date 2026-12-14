# Panel QC: per plastome, nearest conspecific vs nearest other species (differences per variable site covered by both).
# In: data/pairdist.npz, data/table.json. Out: results/panel_qc.tsv, results/species_dist.tsv
import json, sys, signal
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write('walltime\n'), sys.exit(2))); signal.alarm(600)
D = '/home/mjarnold/advent-work/dend-identity'
z = np.load(f'{D}/data/pairdist.npz'); acc = list(z['acc']); t = json.load(open(f'{D}/data/table.json'))
sp = [t['species'][a] for a in acc]
cov = z['both'].diagonal()
d = np.where(z['both'] >= 5000, z['diff'] / np.maximum(z['both'], 1), np.nan)
np.fill_diagonal(d, np.nan)
out = open(f'{D}/results/panel_qc.tsv', 'w')
out.write('acc\tspecies\tcovered_var\tnearest_same\tnearest_other\tnearest_other_sp\tflag\n')
for i, a in enumerate(acc):
    same = [j for j in range(len(acc)) if sp[j] == sp[i] and j != i and not np.isnan(d[i, j])]
    oth = [j for j in range(len(acc)) if sp[j] != sp[i] and not np.isnan(d[i, j])]
    ns = min((d[i, j] for j in same), default=np.nan)
    jo = min(oth, key=lambda j: d[i, j]) if oth else None
    no = d[i, jo] if jo is not None else np.nan
    flag = 'OTHER_CLOSER' if same and no < ns else ''
    if cov[i] < 20000: flag += ' LOW_COVER'
    out.write(f'{a}\t{sp[i]}\t{cov[i]}\t{ns:.4f}\t{no:.4f}\t{sp[jo] if jo is not None else ""}\t{flag.strip()}\n')
out.close()
# species-level minimum distance between species (what the read caller must separate)
S = sorted(set(sp)); idx = {s: [i for i in range(len(acc)) if sp[i] == s] for s in S}
with open(f'{D}/results/species_dist.tsv', 'w') as o:
    o.write('sp1\tsp2\tmin_dist\tmedian_dist\n')
    for x in range(len(S)):
        for y in range(x + 1, len(S)):
            v = d[np.ix_(idx[S[x]], idx[S[y]])]; v = v[~np.isnan(v)]
            if len(v): o.write(f'{S[x]}\t{S[y]}\t{v.min():.4f}\t{np.median(v):.4f}\n')
