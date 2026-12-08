"""POST-HOC: is subject size (SAM mask area fraction) a style confound? AUC of -area (white vs normal) per species,
Spearman(w, area) within normals, and LOSO logistic [mw, area] vs [mw, area, w] on the Test-5 pooled masked set."""
import json, sys, signal; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np; from scipy.stats import spearmanr; from sklearn.linear_model import LogisticRegression
sys.path.insert(0, sys.path[0]); from lib import auc, direction, observer_split
man = json.load(open("data/manifest.json")); Z = np.load("data/emb.npz"); M = json.load(open("data/mask_white.json"))
ix = {int(p): i for i, p in enumerate(Z["photo_id"])}; man = [x for x in man if x["photo_id"] in ix]; E = Z["emb"][[ix[x["photo_id"]] for x in man]]
sp = np.array([x["species"] for x in man]); y = np.array([x["label"] for x in man]); grp = np.array([x["group"] for x in man]); users = np.array([x["user_id"] for x in man])
mw = np.array([M[str(x["photo_id"])].get("mask_white", np.nan) for x in man]); ar = np.array([M[str(x["photo_id"])].get("area_frac", np.nan) for x in man]); hm = np.isfinite(mw)
bi = np.flatnonzero(grp == "build"); A = observer_split(users[bi]); w = direction(E[bi[A]], y[bi[A]]); s = E @ w
POW = ["Odocoileus virginianus", "Procyon lotor", "Tamias striatus", "Turdus migratorius", "Buteo jamaicensis", "Passer domesticus", "Corvus brachyrhynchos"]
for t in ["Sciurus carolinensis"] + POW:
    k = (sp == t) & hm; kn = k & (y == 0)
    print(f"{t:24s} AUC(-area) {auc(-ar[k], y[k]):.3f}  median area white {np.median(ar[k & (y == 1)]):.3f} normal {np.median(ar[kn]):.3f}  rho(w,area|normal) {spearmanr(s[kn], ar[kn])[0]:+.2f}")
P = (np.isin(sp, POW) | (grp == "hardneg")) & hm
def center(v):
    c = np.full(len(v), np.nan)
    for t in set(sp[P]): k = P & (sp == t); c[k] = v[k] - np.median(v[k & (y == 0)])
    return c[P]
cm, ca, cw, la = center(mw), center(np.log(ar)), center(s), None; yp, spp = y[P], sp[P]
def loso(X):
    X = (X - X.mean(0)) / X.std(0); p = np.zeros(len(yp))
    for t in np.unique(spp): te = spp == t; p[te] = LogisticRegression().fit(X[~te], yp[~te]).decision_function(X[te])
    return auc(p, yp)
print(f"LOSO pooled AUC: [mw] {loso(cm[:, None]):.3f}  [mw, log-area] {loso(np.c_[cm, ca]):.3f}  [mw, log-area, w] {loso(np.c_[cm, ca, cw]):.3f}")
