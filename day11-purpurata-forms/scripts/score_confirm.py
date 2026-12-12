"""Confirmation test (PREREG_confirm.md): train on the U2b rule-B Flickr rows, test once on the held-out judged/curated
photos (AOS OrchidPro, CAOB, Smithsonian). Same features and model family as U2 (scaler -> PCA<=128 -> balanced L2
logistic, C by inner grouped 3-fold CV on the training rows); test BA = macro recall over the evaluated classes.
Usage: python -s scripts/score_confirm.py data/emb_confirm.npz results/results_confirm.json"""

import collections
import csv
import json
import os
import signal
import sys
import warnings

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
MIN_PLANTS, NPERM, NBOOT, CS = 5, int(os.environ.get("NPERM", 30)), 2000, (0.001, 0.01, 0.1, 1.0)
FEATS = ("orchidclip", "bioclip2", "hist_global", "hist_grid")
AXES = {
    "lipcolor": "purpurata",
    "petal": "purpurata",
    "lippattern": "purpurata",
    "icolor": "intermedia",
    "ipattern": "intermedia",
}

# ---- training side: U2b rule-B rows (exact indices and classes from results_U2bB.json)
man = list(csv.DictReader(open("data/manifest_U2b.csv")))
E = np.load("data/emb_U2b.npz")
assert list(E["id"]) == [m["id"] for m in man]
RB = json.load(open("results/results_U2bB.json"))
GB = np.load("results/results_U2bB_groups.npz")
G = GB["G2"]
# ---- test side
C = [
    r
    for r in csv.DictReader(open("data/confirm/manifest.tsv"), delimiter="\t")
    if r["path"]
]
EC = np.load(sys.argv[1])
ids_c = list(EC["id"])
assert ids_c == [r["path"][len("/mnt/c/advent-bulk/purpurata/") : -4] for r in C], (
    "confirm manifest/embedding order mismatch"
)
assert EC["ok"].all(), "unreadable confirm image"


def fit(X, y, g, c=None):
    sc = StandardScaler().fit(X)
    Z = sc.transform(X)
    pca = PCA(min(128, X.shape[1], len(y) // 2), random_state=0).fit(Z)
    Z = pca.transform(Z)
    if (
        c is None
    ):  # inner grouped 3-fold CV on balanced accuracy (analyze.py oof inner loop)
        best = -1
        for cand in CS:
            s = []
            for a, b in StratifiedGroupKFold(3, shuffle=True, random_state=0).split(
                Z, y, g
            ):
                p = (
                    LogisticRegression(C=cand, class_weight="balanced", max_iter=3000)
                    .fit(Z[a], y[a])
                    .predict(Z[b])
                )
                s.append(np.mean([np.mean(p[y[b] == k] == k) for k in np.unique(y[b])]))
            if np.mean(s) > best:
                best, c = np.mean(s), cand
    m = LogisticRegression(C=c, class_weight="balanced", max_iter=3000).fit(Z, y)
    return (lambda Xt: m.predict(pca.transform(sc.transform(Xt)))), c


def ba(y, p, classes):
    return float(np.mean([np.mean(p[y == k] == k) for k in classes]))


def boot(correct, y, plant, classes, seed=1):
    up = np.unique(plant)
    mem = {u: np.where(plant == u)[0] for u in up}
    rng, out = np.random.default_rng(seed), []
    for _ in range(NBOOT):
        i = np.concatenate([mem[u] for u in rng.choice(up, len(up))])
        out.append(
            np.nanmean(
                [
                    np.mean(correct[i][y[i] == k]) if np.any(y[i] == k) else np.nan
                    for k in classes
                ]
            )
        )
    return np.array(out)


def plant_ba(correct, y, plant, classes):  # secondary: each plant one vote
    r = []
    for k in classes:
        ps = np.unique(plant[y == k])
        r.append(np.mean([correct[(plant == p) & (y == k)].mean() for p in ps]))
    return float(np.mean(r))


src = np.array([r["source"] for r in C])
plant = np.array([r["plant_id"] for r in C])
inc = np.array([r["in_confirm"] == "1" for r in C])
R = {"axes": {}}
for ax, sp in AXES.items():
    tr = np.array(RB["primary"][ax]["_idx"])
    ytr = np.array([man[i][ax] for i in tr])
    train_classes = sorted(set(ytr))
    assert train_classes == sorted(RB["primary"][ax]["classes"])
    lab = np.array([r[ax] for r in C])
    te_all = np.array(
        [
            i
            for i in np.where(inc)[0]
            if C[i]["taxon"] == sp and lab[i] and "|" not in lab[i]
        ],
        int,
    )
    npl = {k: len(set(plant[te_all][lab[te_all] == k])) for k in set(lab[te_all])}
    ev = sorted(k for k in npl if npl[k] >= MIN_PLANTS and k in train_classes)
    out = dict(
        train_n=len(tr),
        train_classes=train_classes,
        test_counts={
            k: dict(photos=int((lab[te_all] == k).sum()), plants=v)
            for k, v in sorted(npl.items(), key=lambda t: -t[1])
        },
        eval_classes=ev,
        chance=1 / len(train_classes),
    )
    if len(ev) < 2:
        out["untestable"] = True
        R["axes"][ax] = out
        print(ax, "untestable", out["test_counts"], flush=True)
        continue
    te = np.array([i for i in te_all if lab[i] in ev], int)
    yte, pte = lab[te], plant[te]
    out.update(n=len(te), plants=len(set(pte)))
    preds, Bs = {}, {}
    for f in FEATS:
        pred_fn, c = fit(E[f][tr], ytr, G[tr])
        p = pred_fn(EC[f][te])
        preds[f] = p
        corr = (p == yte).astype(float)
        Bs[f] = boot(corr, yte, pte, ev)
        o = dict(
            ba=ba(yte, p, ev),
            C=c,
            ci=[float(np.percentile(Bs[f], 2.5)), float(np.percentile(Bs[f], 97.5))],
            plant_ba=plant_ba(corr, yte, pte, ev),
            per_class={k: float(np.mean(p[yte == k] == k)) for k in ev},
            confusion={k: dict(collections.Counter(p[yte == k])) for k in ev},
            by_source={
                s: ba(yte[m], p[m], [k for k in ev if np.any(yte[m] == k)])
                for s, m in (("aos", src[te] == "aos"), ("caob+si", src[te] != "aos"))
                if m.any()
            },
        )
        out[f] = o
    for f in ("orchidclip", "bioclip2"):
        o = out[f]
        d, d2 = Bs[f] - Bs["hist_global"], Bs[f] - Bs["hist_grid"]
        o["delta_vs_hist"] = o["ba"] - out["hist_global"]["ba"]
        o["delta_ci"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        o["delta_vs_grid"] = o["ba"] - out["hist_grid"]["ba"]
        o["delta_grid_ci"] = [
            float(np.percentile(d2, 2.5)),
            float(np.percentile(d2, 97.5)),
        ]
        rng, sh, shx = np.random.default_rng(0), [], []
        for k in range(NPERM):
            ys = rng.permutation(ytr)
            ps_ = fit(E[f][tr], ys, G[tr], c=0.1)[0](EC[f][te])
            sh.append(ba(yte, ps_, ev))
            # amendment 1: label-independent BA of this run = mean over eval classes of its prediction share
            shx.append(sh[-1] - float(np.mean([np.mean(ps_ == k) for k in ev])))
        o["shuffled_mean"], o["shuffled_q95"] = (
            float(np.mean(sh)),
            float(np.percentile(sh, 95)),
        )
        o["shuffled_excess"] = float(np.mean(shx))
        o["pass"] = bool(
            o["delta_vs_hist"] >= 0.05
            and o["delta_ci"][0] > 0
            and o["ba"] > o["shuffled_q95"]
        )
        o["clean_fail"] = bool(o["delta_ci"][1] < 0.05)
    # descriptive: test rows of training classes with < MIN_PLANTS plants
    small = np.array(
        [i for i in te_all if lab[i] not in ev and lab[i] in train_classes], int
    )
    if len(small):
        pf, _ = fit(E["orchidclip"][tr], ytr, G[tr], c=out["orchidclip"]["C"])
        ps = pf(EC["orchidclip"][small])
        out["small_classes_orchidclip"] = {
            k: dict(
                n=int((lab[small] == k).sum()),
                pred=dict(collections.Counter(ps[lab[small] == k])),
            )
            for k in sorted(set(lab[small]))
        }
    R["axes"][ax] = out
    print(
        ax,
        json.dumps(
            {f: (round(out[f]["ba"], 3), out[f].get("delta_ci")) for f in FEATS}
        ),
        flush=True,
    )

# ---- positive control: species (purpurata vs intermedia), train = balanced rule-B capped rows, test = all usable confirm photos
sp_tr = np.array([m["species"] for m in man])
rng = np.random.default_rng(7)
pi, ii = (
    np.where(GB["capped"] & (sp_tr == "purpurata"))[0],
    np.where(GB["capped"] & (sp_tr == "intermedia"))[0],
)
m_ = min(len(pi), len(ii))
ktr = np.sort(
    np.concatenate(
        [rng.choice(pi, m_, replace=False), rng.choice(ii, m_, replace=False)]
    )
)
usable = np.array(
    [
        i
        for i, r in enumerate(C)
        if r["is_dup"] == "0"
        and r["no_flower"] == "0"
        and not r["flickr_clone_match"]
        and r["label_status"] not in ("cross_or_hybrid", "image_unavailable")
    ],
    int,
)
ysp = np.array([C[i]["taxon"] for i in usable])
pf, c = fit(E["orchidclip"][ktr], sp_tr[ktr], G[ktr])
R["control_species"] = dict(
    n=len(usable),
    C=c,
    ba=ba(ysp, pf(EC["orchidclip"][usable]), ["intermedia", "purpurata"]),
)
print("control_species", R["control_species"], flush=True)


# ---- verdicts (PREREG_confirm.md)
def verdict(color_ax, pattern_axes):
    A, P = R["axes"], "orchidclip"
    tested = [a for a in [color_ax] + pattern_axes if not A[a].get("untestable")]
    ctrl = R["control_species"]["ba"] >= 0.90 and all(
        A[a][P]["shuffled_excess"] <= 0.05 for a in tested
    )
    c = A[color_ax]
    pat = [A[a] for a in pattern_axes if not A[a].get("untestable")]
    if not ctrl or c.get("untestable"):
        return "BLOCKED", bool(ctrl)
    if c[P]["pass"] and any(a[P]["pass"] for a in pat):
        return "SIGNAL", True
    if c[P]["clean_fail"] or (
        c[P]["pass"] and pat and all(a[P]["clean_fail"] for a in pat)
    ):
        return "NULL", True
    return "UNCLEAR", True


R["verdict_purpurata"], R["controls_ok_purpurata"] = verdict(
    "lipcolor", ["petal", "lippattern"]
)
R["verdict_intermedia"], R["controls_ok_intermedia"] = verdict("icolor", ["ipattern"])
json.dump(R, open(sys.argv[2], "w"), indent=1, default=str)
print(
    "VERDICT purpurata",
    R["verdict_purpurata"],
    "intermedia",
    R["verdict_intermedia"],
    flush=True,
)
