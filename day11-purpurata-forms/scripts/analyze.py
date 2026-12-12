"""Pre-registered scoring (PREREG.md). Photographer-held-out form classification per grower axis, embedding vs
color-histogram baseline, with shuffled-label and planted controls.
Usage: python -s scripts/analyze.py data/manifest.csv data/emb.npz results/results.json"""

import collections
import csv
import json
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)
import warnings

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

warnings.filterwarnings("ignore")

MIN_N, MIN_G, REPS, NPERM, NBOOT = 20, 6, 3, 30, 2000
AXES = ["lipcolor", "petal", "lippattern"]
man = list(csv.DictReader(open(sys.argv[1])))
E = np.load(sys.argv[2])
assert list(E["id"]) == [m["id"] for m in man], "manifest/embedding order mismatch"
keep = E["ok"].astype(bool)
FEATS = {
    "orchidclip": E["orchidclip"],
    "bioclip2": E["bioclip2"],
    "hist_global": E["hist_global"],
    "hist_grid": E["hist_grid"],
}

# ---- groups: photographer, merged across owners by near-duplicate images; near-dups collapsed to one photo
n = len(man)
parent = list(range(n))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def union(a, b):
    parent[find(a)] = find(b)


first = {}
for i, m in enumerate(man):
    if m["owner"] in first:
        union(i, first[m["owner"]])
    else:
        first[m["owner"]] = i
bits = np.unpackbits(E["dhash"], axis=1).astype(np.int8)
ham = (bits[:, None, :] != bits[None, :, :]).sum(-1)
dup = np.zeros(n, bool)
ncross = 0
for i in range(n):
    if not keep[i]:
        continue
    for j in range(i):
        if keep[j] and not dup[j] and ham[i, j] <= 6:
            if man[i]["owner"] != man[j]["owner"]:
                ncross += 1
            union(i, j)
            dup[i] = True
            break
grp = np.array([find(i) for i in range(n)])
use = keep & ~dup
print(
    f"photos {n}, unreadable {int((~keep).sum())}, near-dups collapsed {int(dup.sum())} (cross-owner {ncross}), groups {len(set(grp[use]))}"
)


def task(rows_mask, labels):
    """eligible single-label rows; classes with >= MIN_N photos from >= MIN_G groups"""
    idx = [
        i for i in np.where(rows_mask & use)[0] if labels[i] and "|" not in labels[i]
    ]
    c = collections.Counter(labels[i] for i in idx)
    g = collections.defaultdict(set)
    for i in idx:
        g[labels[i]].add(grp[i])
    ok = sorted(k for k in c if c[k] >= MIN_N and len(g[k]) >= MIN_G)
    idx = np.array([i for i in idx if labels[i] in ok], int)
    counts = {k: dict(n=c[k], groups=len(g[k])) for k in sorted(c, key=lambda k: -c[k])}
    return idx, np.array([labels[i] for i in idx]), ok, counts


def bal_acc(y, pred, classes):
    return float(np.mean([np.mean(pred[y == k] == k) for k in classes]))


def _lr(c):
    return LogisticRegression(C=c, class_weight="balanced", max_iter=3000)


def oof(X, y, g, seed, grouped=True, fixed_c=None):
    """out-of-fold predictions. Per outer fold: scaler + PCA(<=128) fit on the outer-train rows only (unsupervised),
    then L2 logistic; C from {0.001, 0.01, 0.1, 1} by inner 3-fold (grouped) CV on balanced accuracy, unless fixed_c"""
    P = np.empty(len(y), object)
    mk = (lambda k: StratifiedGroupKFold(k, shuffle=True, random_state=seed)) if grouped else (lambda k: StratifiedKFold(k, shuffle=True, random_state=seed))
    for tr, te in mk(5).split(X, y, g):
        sc = StandardScaler().fit(X[tr]); Z = sc.transform(X)
        pca = PCA(min(128, X.shape[1], len(tr) // 2), random_state=0).fit(Z[tr]); Z = pca.transform(Z)
        c = fixed_c
        if c is None:
            best = -1
            folds = list(mk(3).split(Z[tr], y[tr], g[tr]))
            for cand in (0.001, 0.01, 0.1, 1.0):
                sc_ = []
                for a, b in folds:
                    m = _lr(cand).fit(Z[tr][a], y[tr][a]); pr = m.predict(Z[tr][b])
                    sc_.append(np.mean([np.mean(pr[y[tr][b] == k] == k) for k in np.unique(y[tr][b])]))
                if np.mean(sc_) > best: best, c = np.mean(sc_), cand
        P[te] = _lr(c).fit(Z[tr], y[tr]).predict(Z[te])
    return P


def correct_frac(X, y, g, reps=REPS, grouped=True):
    C = np.zeros(len(y))
    preds = []
    for s in range(reps):
        p = oof(X, y, g, s, grouped)
        C += p == y
        preds.append(p)
    return C / reps, preds


def boot_ba(cf, y, g, classes, rng, nb=NBOOT):
    ug = np.unique(g)
    members = {u: np.where(g == u)[0] for u in ug}
    out = []
    for _ in range(nb):
        idx = np.concatenate([members[u] for u in rng.choice(ug, len(ug))])
        out.append(
            [
                np.mean(cf[idx][y[idx] == k]) if np.any(y[idx] == k) else np.nan
                for k in classes
            ]
        )
    return np.array(out)


def score_axis(name, idx, y, classes, models=("orchidclip", "bioclip2"), perms=True):
    g = grp[idx]
    rng = np.random.default_rng(0)
    res = dict(n=len(idx), groups=len(set(g)), classes=classes, chance=1 / len(classes))
    cfs = {}
    for f in list(models) + ["hist_global", "hist_grid"]:
        cf, preds = correct_frac(FEATS[f][idx], y, g)
        cfs[f] = cf
        res[f] = dict(
            ba=float(np.mean([bal_acc(y, p, classes) for p in preds])),
            per_class={k: float(np.mean(cf[y == k])) for k in classes},
            confusion={k: dict(collections.Counter(preds[0][y == k])) for k in classes},
        )
    B = {
        f: np.nanmean(boot_ba(cfs[f], y, g, classes, np.random.default_rng(1)), 1)
        for f in cfs
    }  # same seed => paired groups
    for f in cfs:
        res[f]["ci"] = [
            float(np.percentile(B[f], 2.5)),
            float(np.percentile(B[f], 97.5)),
        ]
    for f in models:
        d = B[f] - B["hist_global"]
        res[f]["delta_vs_hist"] = float(res[f]["ba"] - res["hist_global"]["ba"])
        res[f]["delta_ci"] = [
            float(np.percentile(d, 2.5)),
            float(np.percentile(d, 97.5)),
        ]
        d2 = B[f] - B["hist_grid"]
        res[f]["delta_vs_grid"] = float(res[f]["ba"] - res["hist_grid"]["ba"])
        res[f]["delta_grid_ci"] = [
            float(np.percentile(d2, 2.5)),
            float(np.percentile(d2, 97.5)),
        ]
        rp = correct_frac(FEATS[f][idx], y, g, reps=1, grouped=False)[1][0]
        res[f]["photo_split_ba"] = bal_acc(y, rp, classes)  # leak size (not grouped)
        if perms:
            sh = []
            for k in range(NPERM):
                ys = rng.permutation(y)
                sh.append(bal_acc(ys, oof(FEATS[f][idx], ys, g, 100 + k, fixed_c=0.1), classes))
            res[f]["shuffled_mean"] = float(np.mean(sh))
            res[f]["shuffled_q95"] = float(np.percentile(sh, 95))
        res[f]["pass"] = bool(
            res[f]["delta_vs_hist"] >= 0.05
            and res[f]["delta_ci"][0] > 0
            and (not perms or res[f]["ba"] > res[f]["shuffled_q95"])
        )
        res[f]["clean_fail"] = bool(res[f]["delta_ci"][1] < 0.05)
    print(
        name,
        json.dumps(
            {
                k: (v["ba"], v.get("delta_ci"))
                for k, v in res.items()
                if isinstance(v, dict) and "ba" in v
            }
        ),
        flush=True,
    )
    return res


R = {
    "groups_total": len(set(grp[use])),
    "near_dups": int(dup.sum()),
    "cross_owner_dups": ncross,
    "axes": {},
    "counts": {},
}
pur = np.array([m["species"] == "purpurata" for m in man])
for ax in AXES:
    lab = [m[ax] for m in man]
    idx, y, classes, counts = task(pur, lab)
    R["counts"][ax] = counts
    R["axes"][ax] = (
        score_axis(ax, idx, y, classes)
        if len(classes) >= 2
        else {"untestable": True, "classes": classes}
    )

# ---- planted control K1: purpurata vs intermedia (species), balanced by subsampling to the smaller side
rng = np.random.default_rng(7)
sp = np.array([m["species"] for m in man])
pi, ii = np.where(pur & use)[0], np.where((sp == "intermedia") & use)[0]
m_ = min(len(pi), len(ii))
kidx = np.sort(
    np.concatenate(
        [rng.choice(pi, m_, replace=False), rng.choice(ii, m_, replace=False)]
    )
)
R["planted_species"] = score_axis(
    "planted_species", kidx, sp[kidx], ["intermedia", "purpurata"], perms=False
)
# ---- planted control K2: alba vs any colored lip (day-2 binary), purpurata single-label lipcolor rows
lab = np.array([m["lipcolor"] for m in man])
aidx = np.array([i for i in np.where(pur & use)[0] if lab[i] and "|" not in lab[i]])
ya = np.where(lab[aidx] == "alba", "alba", "colored")
R["planted_alba"] = score_axis(
    "planted_alba", aidx, ya, ["alba", "colored"], perms=False
)

# ---- secondary: C. intermedia named forms (single-label rows, same class rule), descriptive
iidx, iy, icl, icounts = task(sp == "intermedia", [m["lipcolor"] for m in man]); R["counts"]["intermedia"] = icounts
if len(icl) >= 2: R["intermedia_forms"] = score_axis("intermedia_forms", iidx, iy, icl, perms=False)

# ---- secondary: petal pattern within the largest lip-color class with >= 2 petal classes of >= 10 photos / 4 groups
lc, pt = np.array([m["lipcolor"] for m in man]), np.array([m["petal"] for m in man])
best = None
for c in collections.Counter(lc[pur & use]).most_common():
    if not c[0] or "|" in c[0]:
        continue
    sel = pur & use & (lc == c[0])
    cc = collections.Counter(x for x in pt[sel] if x and "|" not in x)
    okc = [k for k, v in cc.items() if v >= 10 and len(set(grp[sel & (pt == k)])) >= 4]
    if len(okc) >= 2:
        best = (c[0], sorted(okc))
        break
if best:
    sidx = np.where(pur & use & (lc == best[0]) & np.isin(pt, best[1]))[0]
    R["petal_within_" + best[0]] = score_axis(
        "petal_within_" + best[0], sidx, pt[sidx], best[1], perms=False
    )

# ---- verdict (PREREG rule, primary model orchidclip)
A, P = R["axes"], "orchidclip"
ctrl_ok = R["planted_species"][P]["ba"] >= 0.90 and all(
    A[a][P]["shuffled_mean"] <= A[a]["chance"] + 0.05
    for a in AXES
    if not A[a].get("untestable")
)
color = A["lipcolor"]
pat = [A[a] for a in ("petal", "lippattern") if not A[a].get("untestable")]
if not ctrl_ok or color.get("untestable"):
    v = "BLOCKED"
elif color[P]["pass"] and any(a[P]["pass"] for a in pat):
    v = "SIGNAL"
elif (color[P]["clean_fail"]) or (
    color[P]["pass"] and pat and all(a[P]["clean_fail"] for a in pat)
):
    v = "NULL"
else:
    v = "UNCLEAR"
R["verdict"] = v
R["controls_ok"] = bool(ctrl_ok)
os.makedirs(os.path.dirname(sys.argv[3]), exist_ok=True)
json.dump(R, open(sys.argv[3], "w"), indent=1, default=str)
print("VERDICT", v)
