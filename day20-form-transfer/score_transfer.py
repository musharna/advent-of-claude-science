"""Transfer test (PREREG_transfer.md): C. purpurata form directions (U2b rule-B rows) scored on other species' photos.
Usage: python -s transfer/score_transfer.py TEST_EMB.npz TEST_MANIFEST.csv OUT.json [planted|null]"""

import collections
import csv
import json
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(2 * 3600)
import numpy as np
from scipy.stats import rankdata

MAP = {
    "coerulea": ("lipcolor", "slate"),
    "semialba": ("lipcolor", "semialba"),
    "alba": ("lipcolor", "alba"),
    "rubra": ("lipcolor", "rubra"),
    "sanguinea": ("lipcolor", "sanguinea"),
    "carnea": ("lipcolor", "carnea"),
    "vinicolor": ("lipcolor", "vinicolor"),
    "suave": ("lipcolor", "suave"),
    "flammea": ("petal", "flammea"),
    "striata": ("petal", "striata"),
}
FEATS = ("orchidclip", "hist_global", "bioclip2")
NBOOT, NPERM = 2000, 200
MODE = sys.argv[4] if len(sys.argv) > 4 else "real"

# ---- training side
man = list(csv.DictReader(open("data/manifest_U2b.csv")))
E = np.load("data/emb_U2b.npz")
assert list(E["id"]) == [m["id"] for m in man]
RB = json.load(open("results/results_U2bB.json"))["primary"]
G = np.load("results/results_U2bB_groups.npz")["G2"]
IDX = {ax: np.array(RB[ax]["_idx"]) for ax in ("lipcolor", "petal")}
YTR = {ax: np.array([man[i][ax] for i in IDX[ax]]) for ax in IDX}
ALL = np.unique(np.concatenate(list(IDX.values())))


def l2(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def gb(X, rows):
    """Group-balanced mean: mean over U2b groups of each group's mean feature."""
    g = G[rows]
    return np.mean([X[rows[g == k]].mean(0) for k in np.unique(g)], 0)


def directions(f, y=None):
    X = l2(E[f].astype(np.float64))
    m = gb(X, ALL)
    out = {}
    for form, (ax, c) in MAP.items():
        yy = YTR[ax] if y is None else y[ax]
        rows = IDX[ax][yy == c]
        out[form] = l2(gb(X, rows) - m) if len(rows) else None
    return out, m


# ---- test side
T = list(csv.DictReader(open(sys.argv[2])))
ET = np.load(sys.argv[1])
assert list(ET["id"]) == [t["id"] for t in T], "manifest/embedding order mismatch"
ok = ET["ok"].astype(bool)
T = [t for t, o in zip(T, ok) if o]
XT = {f: l2(ET[f][ok].astype(np.float64)) for f in FEATS}
sp = np.array([t["species"] for t in T])
form = np.array([t["form"] for t in T])
owner = np.array([t["owner"] for t in T])
neg_all = np.isin(form, ["plain", "tipo"])
rng0 = np.random.default_rng(0)
if MODE == "null":  # shuffle labels within species
    for s in np.unique(sp):
        i = np.where(sp == s)[0]
        form[i] = rng0.permutation(form[i])
    neg_all = np.isin(form, ["plain", "tipo"])
D = {f: directions(f) for f in FEATS}
if MODE == "planted":  # fake positives = copies of negatives + 0.5 w_f, OrchidCLIP only
    for f in FEATS:
        XT[f] = XT[f].copy()
    for s in np.unique(sp):
        ni = np.where((sp == s) & neg_all)[0]
        for fm in np.unique(form[(sp == s) & ~neg_all]):
            pi = np.where((sp == s) & (form == fm))[0]
            src = rng0.choice(ni, len(pi))
            for f in FEATS:
                XT[f][pi] = XT[f][src]
            XT["orchidclip"][pi] = l2(
                XT["orchidclip"][pi] + 0.5 * D["orchidclip"][0][fm]
            )

units = sorted({(s, fm) for s, fm in zip(sp, form) if fm in MAP})


def auc(a, b):
    """P(a > b) with ties as 1/2 (Mann-Whitney)."""
    if len(a) == 0 or len(b) == 0:
        return np.nan
    r = rankdata(np.concatenate([a, b]))
    return (r[: len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))


def unit_idx(s, fm):
    return np.where((sp == s) & (form == fm))[0], np.where((sp == s) & neg_all)[0]


def form_auc(scores, fm, us):
    return float(
        np.mean([auc(scores[p], scores[n]) for p, n in (unit_idx(s, fm) for s in us)])
    )


def boot(scores_by_feat, fm, us, seed=1):
    rng = np.random.default_rng(seed)
    parts = [unit_idx(s, fm) for s in us]
    out = {f: [] for f in scores_by_feat}
    for _ in range(NBOOT):
        draws = []
        for p, n in parts:
            dp, dn = [], []
            for idxs, d in ((p, dp), (n, dn)):
                ow = owner[idxs]
                uo = np.unique(ow)
                for o in rng.choice(uo, len(uo)):
                    d.extend(idxs[ow == o])
            draws.append((np.array(dp), np.array(dn)))
        for f, sc in scores_by_feat.items():
            out[f].append(np.mean([auc(sc[dp], sc[dn]) for dp, dn in draws]))
    return {f: np.array(v) for f, v in out.items()}


R = {"mode": MODE, "n_test": len(T), "units": [list(u) for u in units], "forms": {}}
neg_mean = {f: XT[f][neg_all].mean(0) for f in FEATS}
for fm in MAP:
    us = sorted(s for s, f2 in units if f2 == fm)
    if not us:
        continue
    o = dict(species=us, n_units=len(us))
    sc = {f: XT[f] @ D[f][0][fm] for f in FEATS}
    for f in FEATS:
        o[f] = dict(
            A=form_auc(sc[f], fm, us),
            per_species={
                s: auc(sc[f][unit_idx(s, fm)[0]], sc[f][unit_idx(s, fm)[1]]) for s in us
            },
        )
    gen = XT["orchidclip"] @ l2(D["orchidclip"][1] - neg_mean["orchidclip"])
    o["generic_shift_A"] = form_auc(gen, fm, us)
    if len(us) >= 3:
        B = boot(sc, fm, us)
        for f in FEATS:
            o[f]["ci"] = [
                float(np.percentile(B[f], 2.5)),
                float(np.percentile(B[f], 97.5)),
            ]
        d = B["orchidclip"] - B["hist_global"]
        o["delta_vs_hist"] = o["orchidclip"]["A"] - o["hist_global"]["A"]
        o["delta_ci"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
    R["forms"][fm] = o
    print(fm, len(us), {f: round(o[f]["A"], 3) for f in FEATS}, flush=True)

# permutation null for OrchidCLIP (and the histogram) directions, forms with >= 3 units
tested = [fm for fm, o in R["forms"].items() if o["n_units"] >= 3]
rng = np.random.default_rng(2)
perm = {fm: {f: [] for f in ("orchidclip", "hist_global")} for fm in tested}
for k in range(NPERM):
    y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
    for f in ("orchidclip", "hist_global"):
        Dp = directions(f, y)[0]
        for fm in tested:
            perm[fm][f].append(form_auc(XT[f] @ Dp[fm], fm, R["forms"][fm]["species"]))
for fm in tested:
    o = R["forms"][fm]
    for f in ("orchidclip", "hist_global"):
        o[f]["perm_q95"] = float(np.percentile(perm[fm][f], 95))
        o[f]["perm_mean"] = float(np.mean(perm[fm][f]))
    a = o["orchidclip"]
    if a["ci"][0] > 0.5 and a["A"] > a["perm_q95"]:
        o["verdict"] = "TRANSFERS"
    elif a["ci"][1] < 0.6:
        o["verdict"] = "DOES NOT TRANSFER"
    else:
        o["verdict"] = "UNCLEAR"
    o["beyond_color"] = bool(o["delta_ci"][0] > 0)
    print(
        fm,
        o["verdict"],
        round(a["A"], 3),
        [round(v, 3) for v in a["ci"]],
        "q95",
        round(a["perm_q95"], 3),
        "hist",
        round(o["hist_global"]["A"], 3),
        "beyond color",
        o["beyond_color"],
        flush=True,
    )
nt = sum(R["forms"][fm]["verdict"] == "TRANSFERS" for fm in tested)
if nt >= 2:
    R["verdict"] = "SIGNAL"
elif nt == 0 and all(R["forms"][fm]["verdict"] == "DOES NOT TRANSFER" for fm in tested):
    R["verdict"] = "NULL"
else:
    R["verdict"] = "UNCLEAR"
# descriptive: nearest form among tested forms, centered on each species' negative mean
X = XT["orchidclip"]
cen = {s: X[(sp == s) & neg_all].mean(0) for s in np.unique(sp)}
W = np.stack([D["orchidclip"][0][fm] for fm in tested]) if tested else None
if tested:
    conf = collections.defaultdict(collections.Counter)
    for i in np.where(np.isin(form, tested))[0]:
        conf[form[i]][tested[int(np.argmax(W @ (X[i] - cen[sp[i]])))]] += 1
    R["nearest_form"] = {k: dict(v) for k, v in conf.items()}
    R["nearest_form_ba"] = float(
        np.mean([conf[k][k] / sum(conf[k].values()) for k in conf])
    )
print("VERDICT", R["verdict"], "nearest-form BA", R.get("nearest_form_ba"), flush=True)
json.dump(R, open(sys.argv[3], "w"), indent=1, default=float)
