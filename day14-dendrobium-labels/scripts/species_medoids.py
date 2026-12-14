# Species medoids and outlier records. A record is an outlier if it is >0.01 from its species medoid and closer
# to another species' medoid. Species with 2 records >0.01 apart are UNRESOLVED (cannot tell which is right).
# In: data/pairdist.npz, data/table.json. Out: results/panel_clean.tsv (acc, species, status, medoid_dist, nearest_medoid_sp)
import json, sys, signal
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write('walltime\n'), sys.exit(2))); signal.alarm(600)
D = '/home/mjarnold/advent-work/dend-identity'
z = np.load(f'{D}/data/pairdist.npz'); acc = list(z['acc']); t = json.load(open(f'{D}/data/table.json'))
sp = np.array([t['species'][a] for a in acc]); cov = z['both'].diagonal()
d = np.where(z['both'] >= 5000, z['diff'] / np.maximum(z['both'], 1), np.nan)
ok = cov >= 20000
med = {}
for s in sorted(set(sp)):
    if s == 'sp.': continue
    ix = [i for i in np.where(sp == s)[0] if ok[i]]
    if not ix: continue
    sub = d[np.ix_(ix, ix)].copy(); np.fill_diagonal(sub, 0)
    med[s] = ix[int(np.argmin(np.nanmedian(sub, 1)))]
rows = []
for i, a in enumerate(acc):
    s = sp[i]
    if not ok[i]: rows.append((a, s, 'LOW_COVER', '', '')); continue
    if s == 'sp.': rows.append((a, s, 'NO_SPECIES', '', '')); continue
    md = 0.0 if med[s] == i else d[i, med[s]]
    others = {o: d[i, m] for o, m in med.items() if o != s and not np.isnan(d[i, m])}
    no = min(others, key=others.get)
    n_s = int(sum(ok[j] for j in np.where(sp == s)[0]))
    if md > 0.01 and n_s == 2: st = 'UNRESOLVED'
    elif md > 0.01 and others[no] < md: st = 'OUTLIER'
    else: st = 'OK'
    rows.append((a, s, st, f'{md:.4f}', f'{no}:{others[no]:.4f}'))
with open(f'{D}/results/panel_clean.tsv', 'w') as o:
    o.write('acc\tspecies\tstatus\tmedoid_dist\tnearest_other_medoid\n')
    for r in rows: o.write('\t'.join(map(str, r)) + '\n')
from collections import Counter
print(Counter(r[2] for r in rows))
for r in rows:
    if r[2] not in ('OK',): print(*r, sep='\t')
