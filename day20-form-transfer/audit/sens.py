"""Sensitivity: (1) perm bar + A on test photos from owners NOT in purpurata training rows; (2) joint owner bootstrap."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(2400)
import csv, json, collections
import numpy as np
from scipy.stats import rankdata
W = '/home/mjarnold/advent-work/purpurata-forms/'
DAY = '/home/mjarnold/advent-of-claude-science/day20-form-transfer/'
man = list(csv.DictReader(open(W+'data/manifest_U2b.csv')))
E = np.load(W+'data/emb_U2b.npz')
RB = json.load(open(W+'results/results_U2bB.json'))['primary']
G = np.load(W+'results/results_U2bB_groups.npz')['G2']
T = list(csv.DictReader(open(W+'transfer/data/manifest.csv')))
ET = np.load(W+'transfer/data/emb_transfer.npz')
REF = json.load(open(DAY+'results/transfer_real.json'))['forms']
MAP = {'coerulea':('lipcolor','slate'),'semialba':('lipcolor','semialba'),'alba':('lipcolor','alba'),'rubra':('lipcolor','rubra'),
       'vinicolor':('lipcolor','vinicolor'),'suave':('lipcolor','suave'),'flammea':('petal','flammea'),'striata':('petal','striata')}
IDX = {'lipcolor': np.array(RB['lipcolor']['_idx']), 'petal': np.array(RB['petal']['_idx'])}
YTR = {ax: np.array([man[i][ax] for i in IDX[ax]]) for ax in IDX}
ALL = np.unique(np.concatenate(list(IDX.values())))
def l2(x): return x/np.linalg.norm(x, axis=-1, keepdims=True)
X = l2(E['orchidclip'].astype(np.float64)); XT = l2(ET['orchidclip'].astype(np.float64))
def gb(rows):
    g = G[rows]; return np.mean([X[rows[g==k]].mean(0) for k in np.unique(g)], 0)
m = gb(ALL)
def dirs(y):
    return {f: l2(gb(IDX[ax][y[ax]==c]) - m) for f,(ax,c) in MAP.items()}
sp = np.array([t['species'] for t in T]); form = np.array([t['form'] for t in T]); owner = np.array([t['owner'] for t in T])
neg = np.isin(form, ['plain','tipo'])
tr_owners = {man[i]['owner'] for i in ALL}
keep = np.array([o not in tr_owners for o in owner])
def auc(a, b):
    r = rankdata(np.concatenate([a, b])); return (r[:len(a)].sum() - len(a)*(len(a)+1)/2)/(len(a)*len(b))
def units(f, mask):
    out = []
    for s in REF[f]['species']:
        p = np.where((sp==s)&(form==f)&mask)[0]; n = np.where((sp==s)&neg&mask)[0]
        if len(p) >= 5 and len(set(owner[p])) >= 2 and len(n) >= 10: out.append((p, n))
    return out
def A(sc, us): return float(np.mean([auc(sc[p], sc[n]) for p, n in us]))
D = dirs(YTR)
print('(1) excluding test photos from purpurata-training owners; units re-thresholded (>=5 pos, >=2 owners, >=10 neg)')
U = {f: units(f, keep) for f in MAP}
rng = np.random.default_rng(2); perm = collections.defaultdict(list)
for k in range(200):
    Dp = dirs({ax: rng.permutation(YTR[ax]) for ax in YTR})
    for f in MAP:
        if len(U[f]) >= 3: perm[f].append(A(XT @ Dp[f], U[f]))
for f in MAP:
    if len(U[f]) >= 3:
        print(f'  {f}: units {len(U[f])}  A {A(XT@D[f], U[f]):.3f}  perm mean {np.mean(perm[f]):.3f} q95 {np.percentile(perm[f],95):.3f}   (shipped A {REF[f]["orchidclip"]["A"]:.3f} q95 {REF[f]["orchidclip"]["perm_q95"]:.3f})')
    else:
        print(f'  {f}: units {len(U[f])} (<3, untestable)')
print('(2) joint owner bootstrap (owner drawn once per unit for both sides), 1000 reps, full data')
for f in ['alba','coerulea','rubra','striata','semialba','flammea','suave','vinicolor']:
    us = units(f, np.ones(len(T), bool)); sc = XT @ D[f]
    rng = np.random.default_rng(1); bs = []
    for _ in range(1000):
        vals = []
        for p, n in us:
            ow = np.unique(np.concatenate([owner[p], owner[n]]))
            dr = rng.choice(ow, len(ow))
            cnt = collections.Counter(dr)
            pp = np.concatenate([np.repeat(p[owner[p]==o], c) for o, c in cnt.items()] + [np.array([], int)])
            nn = np.concatenate([np.repeat(n[owner[n]==o], c) for o, c in cnt.items()] + [np.array([], int)])
            if len(pp) and len(nn): vals.append(auc(sc[pp], sc[nn]))
        bs.append(np.mean(vals))
    print(f'  {f}: joint CI {np.percentile(bs,2.5):.3f}-{np.percentile(bs,97.5):.3f}  shipped CI {REF[f]["orchidclip"]["ci"][0]:.3f}-{REF[f]["orchidclip"]["ci"][1]:.3f}')
