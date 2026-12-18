import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
import csv, json, collections, re
import numpy as np
W = '/home/mjarnold/advent-work/purpurata-forms/'
DAY = '/home/mjarnold/advent-of-claude-science/day20-form-transfer/'
man = list(csv.DictReader(open(W+'data/manifest_U2b.csv')))
E = np.load(W+'data/emb_U2b.npz')
T = list(csv.DictReader(open(W+'transfer/data/manifest.csv')))
ET = np.load(W+'transfer/data/emb_transfer.npz')
lab = {r['id']: r for r in csv.DictReader(open(W+'transfer/data/labels.csv'))}
print('labels rows', len(lab), collections.Counter('plain' if r['form']=='plain' else 'form' for r in lab.values()))
print('harvest lines', sum(1 for _ in open(W+'transfer/data/flickr_raw.jsonl')))
# --- leakage: ids
uid = {m['id'] for m in man}
tid = [t['flickr_id'] for t in T]
print('flickr id overlap', len(uid & set(tid)), 'dup ids in test', len(tid)-len(set(tid)))
# dhash
def bits(d): return np.unpackbits(d.astype(np.uint8), axis=1)
bu, bt = bits(E['dhash']), bits(ET['dhash'])
print('dhash dtype', E['dhash'].dtype, ET['dhash'].dtype)
# hamming distance test vs train
ham = (bt[:, None, :] != bu[None, :, :]).sum(2) if False else None
mins = []
for i in range(0, len(bt), 500):
    h = (bt[i:i+500, None, :] != bu[None, :, :]).sum(2)
    mins.append(h.min(1))
mins = np.concatenate(mins)
print('test-vs-U2b dhash min hamming: ==0', (mins == 0).sum(), '<=4', (mins <= 4).sum(), '<=8', (mins <= 8).sum())
# embedding near-dups test vs U2b (orchidclip)
def l2(x): return x/np.linalg.norm(x,axis=1,keepdims=True)
XU, XTt = l2(E['orchidclip'].astype(np.float32)), l2(ET['orchidclip'].astype(np.float32))
cm = (XTt @ XU.T).max(1)
print('test-vs-U2b cos max: >0.99', (cm > 0.99).sum(), '>0.97', (cm > 0.97).sum(), 'max', cm.max())
j = np.argsort(-cm)[:8]
am = (XTt[j] @ XU.T).argmax(1)
for a, b in zip(j, am):
    print('   near-dup', round(float(cm[a]),4), T[a]['flickr_id'], T[a]['species'], T[a]['form'], '|', man[b]['id'], man[b]['species'], man[b]['lipcolor'], man[b]['petal'], 'owners', T[a]['owner'], man[b]['owner'])
# within-test near dups
C = XTt @ XTt.T; np.fill_diagonal(C, 0)
ii, jj = np.where(np.triu(C) > 0.99)
print('within-test pairs cos>0.99:', len(ii))
kinds = collections.Counter()
for a, b in zip(ii, jj):
    ta, tb = T[a], T[b]
    k = ('same_sp' if ta['species']==tb['species'] else 'diff_sp') + ':' + ('same_form' if ta['form']==tb['form'] else ('pos-neg' if {ta['form'],tb['form']}&{'plain','tipo'} and not {ta['form'],tb['form']}<= {'plain','tipo'} else 'other'))
    kinds[k] += 1
print('  ', dict(kinds))
ex = [(T[a]['species'],T[a]['form'],T[b]['species'],T[b]['form'],T[a]['flickr_id'],T[b]['flickr_id']) for a,b in zip(ii,jj) if T[a]['species']!=T[b]['species']][:6]
for e in ex: print('   diff_sp dup', e, lab.get(e[4],{}).get('title'), '|', lab.get(e[5],{}).get('title'))
bth = []
# within-test dhash identical
from collections import defaultdict
dd = defaultdict(list)
for i, d in enumerate(ET['dhash']): dd[bytes(d)].append(i)
grp = [v for v in dd.values() if len(v) > 1]
print('within-test identical dhash groups', len(grp), 'photos', sum(len(v) for v in grp))
# --- unit thresholds
sp = np.array([t['species'] for t in T]); form = np.array([t['form'] for t in T]); owner = np.array([t['owner'] for t in T])
neg = np.isin(form, ['plain','tipo'])
R = json.load(open(DAY+'results/transfer_real.json'))
bad = []
for s, f in R['units']:
    p = (sp==s)&(form==f); n=(sp==s)&neg
    if p.sum()<5 or len(set(owner[p]))<2 or n.sum()<10: bad.append((s,f,p.sum(),len(set(owner[p])),n.sum()))
print('units failing thresholds', bad)
print('max per owner per (sp,class)', max(collections.Counter(zip(sp,form,owner)).values()))
print('negatives per species max', max(collections.Counter(sp[neg]).values()), 'min', min(collections.Counter(sp[neg]).values()))
spp = sorted(set(sp)); print('species', len(spp), 'Phal', [s for s in spp if s.startswith('Phal')])
print('tipo count', (form=='tipo').sum(), collections.Counter(sp[form=='tipo']))
print('form counts', collections.Counter(form))
# genus clash: Cattleya rows whose title says phalaenopsis and vice versa
gc = collections.Counter()
for t in T:
    ti = lab[t['flickr_id']]['title'].lower()
    if t['species'].startswith('Cattleya') and 'phalaenopsis' in ti: gc[('C-title-phal', t['species'], t['form'])] += 1
    if t['species'].startswith('Phal') and re.search(r'cattleya|laelia', ti): gc[('P-title-catt', t['species'], t['form'])] += 1
print('genus clash in manifest', dict(gc))
for t in T:
    ti = lab[t['flickr_id']]['title']
    if t['species']=='Cattleya lueddemanniana' and 'phalaenopsis' in ti.lower(): print('   ', ti); break
# Phal violacea coerulea unit details
v = [t for t in T if t['species']=='Phalaenopsis violacea' and t['form'] in ('coerulea','plain','tipo')]
print('Phal violacea coerulea+neg', len(v), collections.Counter(t['form'] for t in v))
OPEN = {'4','5','9','10'}
vo = [t for t in v if t['license'] in OPEN]
print('  open', len(vo), collections.Counter(t['license'] for t in vo), sorted({lab[t['flickr_id']]['ownername'] for t in vo}))
print('licenses all test', collections.Counter(t['license'] for t in T))
pc = R['forms']['coerulea']['orchidclip']['per_species']
print('coerulea per-sp AUC min/max', min(pc.values()), max(pc.values()), sorted((round(x,3),s) for s,x in pc.items())[:4])
print('n Phal per-sp in coerulea', [s for s in pc if s.startswith('Phal')])
