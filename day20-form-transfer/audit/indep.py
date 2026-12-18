"""Independent recomputation of directions + A (own code), owner-overlap sensitivity, null-structure probe."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1500)
import csv, json, collections
import numpy as np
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
       'carnea':('lipcolor','carnea'),'vinicolor':('lipcolor','vinicolor'),'suave':('lipcolor','suave'),'flammea':('petal','flammea'),'striata':('petal','striata')}
lip = np.array(RB['lipcolor']['_idx']); pet = np.array(RB['petal']['_idx'])
ALL = np.array(sorted(set(lip) | set(pet)))
def nrm(x): return x/np.linalg.norm(x, axis=-1, keepdims=True)
def gbm(X, rows):
    d = collections.defaultdict(list)
    for r in rows: d[G[r]].append(X[r])
    return np.mean([np.mean(v, 0) for v in d.values()], 0)
sp = np.array([t['species'] for t in T]); form = np.array([t['form'] for t in T]); owner = np.array([t['owner'] for t in T])
neg = np.isin(form, ['plain','tipo'])
def auc(a, b):
    # brute-force pairwise, ties 1/2
    a = np.asarray(a)[:, None]; b = np.asarray(b)[None, :]
    return float(((a > b).sum() + 0.5*(a == b).sum()) / (a.size*b.size))
def A_of(score, f, mask=None):
    out = []
    for s in REF[f]['species']:
        p = (sp==s)&(form==f); n = (sp==s)&neg
        if mask is not None: p &= mask; n &= mask
        if p.sum()==0 or n.sum()==0: continue
        out.append(auc(score[p], score[n]))
    return float(np.mean(out)), len(out)
res = {}
for feat in ('orchidclip','hist_global','bioclip2'):
    X = nrm(E[feat].astype(np.float64)); XT = nrm(ET[feat].astype(np.float64))
    m = gbm(X, ALL)
    for f,(ax,c) in MAP.items():
        idx = lip if ax=='lipcolor' else pet
        rows = [i for i in idx if man[i][ax]==c]
        w = nrm(gbm(X, rows) - m)
        a,_ = A_of(XT @ w, f)
        res[(feat,f)] = a
        print(feat, f, len(rows), 'A', round(a,6), 'ref', round(REF[f][feat]['A'],6), 'diff', abs(a-REF[f][feat]['A']) < 1e-9)
# owner overlap: test photos whose owner is also in purpurata training rows
tr_owners = {man[i]['owner'] for i in ALL}
ov = np.array([o in tr_owners for o in owner])
print('test photos from training owners', ov.sum(), 'of', len(T), '; owners', len(set(owner[ov])), 'of', len(set(owner)))
print('  by form', collections.Counter(form[ov]))
X = nrm(E['orchidclip'].astype(np.float64)); XT = nrm(ET['orchidclip'].astype(np.float64))
m = gbm(X, ALL)
for f in ['alba','coerulea','rubra','striata','semialba','flammea','suave','vinicolor']:
    ax, c = MAP[f]; idx = lip if ax=='lipcolor' else pet
    w = nrm(gbm(X, [i for i in idx if man[i][ax]==c]) - m)
    a_all,_ = A_of(XT@w, f); a_ex, nu = A_of(XT@w, f, ~ov)
    print(f'  {f}: A all {a_all:.3f}  excl training owners {a_ex:.3f} ({nu} units)  q95 {REF[f]["orchidclip"]["perm_q95"]:.3f}')
# null structure probe: axis-subset direction (gb(axis rows) - m) and row-mean-vs-gb direction
for ax, idx in (('lipcolor', lip), ('petal', pet)):
    u = nrm(gbm(X, list(idx)) - m)
    rm = nrm(X[idx].mean(0) - m)
    print(ax, 'axis dir: A on', {f: round(A_of(XT@u, f)[0],3) for f in ['alba','coerulea','rubra','semialba','striata','flammea','suave','vinicolor']})
    print(ax, 'row-mean(axis)-gb(ALL): A on', {f: round(A_of(XT@rm, f)[0],3) for f in ['alba','coerulea','rubra','semialba','striata','flammea','suave','vinicolor']})
# owners in both pos and neg within a unit
both = 0; tot = 0
for s, f in [tuple(u) for u in json.load(open(DAY+'results/transfer_real.json'))['units']]:
    p = set(owner[(sp==s)&(form==f)]); n = set(owner[(sp==s)&neg]); tot += 1; both += bool(p & n)
print('units with an owner on both sides', both, 'of', tot)
