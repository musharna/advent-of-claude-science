"""Day 2 audit, test 1: (a) positive control = reproduce held-out AUC 0.990 and PC1 AUC/var share;
(b) PC1 at natural alba prevalence; (c) pixel-only color baselines on the same held-out split."""

import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(540)
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ALBA = Path("/home/mjarnold/collect/alba_2026-11")
norm = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
fuse = lambda a, b: norm(
    np.concatenate([norm(a.astype(np.float32)), norm(b.astype(np.float32))], 1)
)
E = np.load(ALBA / "emb_all.npz")
ek, ok = E["kind"], E["ok"] == 1
EX = fuse(E["feat_v8"], E["feat_v9cw05"])
ekey = np.array([str(k).split(":", 1)[-1] for k in E["key"]])
alba_obs = {l.strip() for l in open(ALBA / "meta/ALBA_OBS_IDS.txt") if l.strip()}
al = np.where((ek == "alba") & ok)[0]
db_all = np.where((ek == "db") & ok)[0]
db = np.array([j for j in db_all if ekey[j].split("_")[0] not in alba_obs])
r = np.random.default_rng(0)
al = r.permutation(al)
db = r.permutation(db)
al_tr, al_te = al[: len(al) // 2], al[len(al) // 2 :]
db_tr, db_te = db[: len(db) // 2], db[len(db) // 2 :]
w = EX[al_tr].mean(0) - EX[db_tr].mean(0)
y_te = np.r_[np.ones(len(al_te)), np.zeros(len(db_te))]
te = np.r_[al_te, db_te]
print(
    f"[control] held-out AUC along w {roc_auc_score(y_te, EX[te] @ w):.4f} (published forms_step2.json 0.9899)"
)
tr = np.r_[al_tr, db_tr]
ytr = np.r_[np.ones(len(al_tr)), np.zeros(len(db_tr))]


def pc1(ix, y):
    X = EX[ix] - EX[ix].mean(0)
    Q = np.linalg.qr(np.random.default_rng(7).standard_normal((X.shape[1], 8)))[0]
    for _ in range(40):
        Q = np.linalg.qr(X.T @ (X @ Q))[0]
    ev, U = np.linalg.eigh(Q.T @ (X.T @ (X @ Q)))
    o = np.argsort(ev)[::-1]
    V = (Q @ U[:, o]).T
    s = np.r_[
        np.sqrt(ev[o][:1]), np.sqrt(max((X * X).sum() - ev[o][0], 0))
    ]  # s[0]^2/sum(s^2) = PC1 share of total variance
    a = [
        max(roc_auc_score(y, X @ V[k]), 1 - roc_auc_score(y, X @ V[k]))
        for k in range(5)
    ]
    return a, s[0] ** 2 / (s**2).sum()


MODE = sys.argv[1]
if MODE == "pca":
    a, v = pc1(tr, ytr)
else:
    a, v = [0] * 5, 0
print(
    f"[control] train-half PCA, albas {len(al_tr)}/{len(tr)}: PC1 AUC {a[0]:.3f} var {v:.3f} (README 0.991, 26%); PC1-5 AUC {np.round(a, 3)}"
)
for frac in (0.10, 0.03, 0.01) if MODE == "pca" else ():
    res = []
    for s_ in range(10):
        g = np.random.default_rng(100 + s_)
        n = max(5, int(round(frac * len(db_tr) / (1 - frac))))
        sub = g.choice(al_tr, n, replace=False)
        ix = np.r_[sub, db_tr]
        y = np.r_[np.ones(n), np.zeros(len(db_tr))]
        a, v = pc1(ix, y)
        res.append((a[0], v, int(np.argmax(a)) + 1))
    res = np.array(res)
    print(
        f"[natural prevalence {frac:.0%}] PC1 AUC median {np.median(res[:, 0]):.3f} (min {res[:, 0].min():.3f}), PC1 var {np.median(res[:, 1]):.3f}, best-separating PC among 1-5: {np.bincount(res[:, 2].astype(int), minlength=6)[1:].tolist()}"
    )


# pixel-only baselines (no learned features): HSV histogram of a center crop
def hsv_feats(p):
    im = Image.open(p)
    im.draft("RGB", (256, 256))
    im = im.convert("RGB")
    im.thumbnail((192, 192))
    W, H = im.size
    im = im.crop((W // 4, H // 4, 3 * W // 4, 3 * H // 4))
    a = np.asarray(im.convert("HSV"), np.float32) / 255
    h, s, v = a[..., 0] * 360, a[..., 1], a[..., 2]
    pink = ((s >= 0.25) & (v >= 0.20) & ((h >= 270) | (h < 20))).mean()
    hist = np.histogramdd(
        np.c_[h.ravel() / 360, s.ravel(), v.ravel()],
        bins=(12, 4, 4),
        range=((0, 1),) * 3,
    )[0].ravel()
    return pink, hist / hist.sum()


if MODE != "pixel":
    sys.exit(0)
ixs = np.r_[tr, te]
P, Hh = [], []
for n_, j in enumerate(ixs):
    if n_ % 500 == 0:
        print("read", n_, flush=True)
    pk, hh = hsv_feats(str(E["path"][j]))
    P.append(pk)
    Hh.append(hh)
P, Hh = np.array(P), np.array(Hh)
ntr = len(tr)
print(
    f"[pixel] held-out AUC, center-crop pink-pixel share (no mask, no model): {roc_auc_score(y_te, -P[ntr:]):.4f}"
)
clf = LogisticRegression(C=10, max_iter=3000).fit(Hh[:ntr], ytr)
print(
    f"[pixel] held-out AUC, logistic on 192-bin HSV color histogram of center crop: {roc_auc_score(y_te, clf.predict_proba(Hh[ntr:])[:, 1]):.4f}"
)
