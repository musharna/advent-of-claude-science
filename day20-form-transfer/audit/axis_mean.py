"""Alternative (not prereg): center each form on its OWN axis mean (lip forms on gb(lip rows), petal on gb(petal rows)), perm null within axis."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1200)
import csv, json, collections
import numpy as np
from scipy.stats import rankdata
W = '/home/mjarnold/advent-work/purpurata-forms/'; DAY = '/home/mjarnold/advent-of-claude-science/day20-form-transfer/'
man = list(csv.DictReader(open(W+'data/manifest_U2b.csv'))); E = np.load(W+'data/emb_U2b.npz')
RB = json.load(open(W+'results/results_U2bB.json'))['primary']; G = np.load(W+'results/results_U2bB_groups.npz')['G2']
T = list(csv.DictReader(open(W+'transfer/data/manifest.csv'))); ET = np.load(W+'transfer/data/emb_transfer.npz')
REF = json.load(open(DAY+'results/transfer_real.json'))['forms']
MAP = {'coerulea':('lipcolor','slate'),'semialba':('lipcolor','semialba'),'alba':('lipcolor','alba'),'rubra':('lipcolor','rubra'),
       'vinicolor':('lipcolor','vinicolor'),'suave':('lipcolor','suave'),'flammea':('petal','flammea'),'striata':('petal','striata')}
IDX = {a: np.array(RB[a]['_idx']) for a in ('lipcolor','petal')}; YTR = {a: np.array([man[i][a] for i in IDX[a]]) for a in IDX}
def l2(x): return x/np.linalg.norm(x, axis=-1, keepdims=True)
X = l2(E['orchidclip'].astype(np.float64)); XT = l2(ET['orchidclip'].astype(np.float64))
def gb(rows): g = G[rows]; return np.mean([X[rows[g==k]].mean(0) for k in np.unique(g)], 0)
MA = {a: gb(IDX[a]) for a in IDX}
def dirs(y): return {f: l2(gb(IDX[a][y[a]==c]) - MA[a]) for f,(a,c) in MAP.items()}
sp = np.array([t['species'] for t in T]); form = np.array([t['form'] for t in T]); neg = np.isin(form, ['plain','tipo'])
def auc(a, b): r = rankdata(np.concatenate([a, b])); return (r[:len(a)].sum()-len(a)*(len(a)+1)/2)/(len(a)*len(b))
U = {f: [(np.where((sp==s)&(form==f))[0], np.where((sp==s)&neg)[0]) for s in REF[f]['species']] for f in MAP}
def A(sc, us): return float(np.mean([auc(sc[p], sc[n]) for p, n in us]))
D = dirs(YTR); rng = np.random.default_rng(2); perm = collections.defaultdict(list)
for _ in range(200):
    Dp = dirs({a: rng.permutation(YTR[a]) for a in YTR})
    for f in MAP: perm[f].append(A(XT@Dp[f], U[f]))
for f in MAP:
    print(f'{f}: A {A(XT@D[f], U[f]):.3f} perm mean {np.mean(perm[f]):.3f} q95 {np.percentile(perm[f],95):.3f}  | shipped A {REF[f]["orchidclip"]["A"]:.3f} mean {REF[f]["orchidclip"]["perm_mean"]:.3f} q95 {REF[f]["orchidclip"]["perm_q95"]:.3f}')
