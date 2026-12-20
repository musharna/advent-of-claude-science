"""One coerulea or many: is the coerulea-vs-light-form direction learned on other species' Flickr photos better than
flower color at telling coerulea from alba/semialba plants on held-out AOS award photos? See PREREG.md.
Inputs: ../data/{manifest.csv, emb_transfer.npz}, audit-day20 fg_feats.npz, Day 19 round-1 preds_real.csv +
emb_family.npz, fg_aos.npz. Usage: python score_one_coerulea.py {null,planted_dir,planted_color,real} -> results/<mode>.json"""

import csv
import json
import signal
import sys

import numpy as np
from scipy.stats import rankdata

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(30 * 60)
MODE = sys.argv[1]
assert MODE in ("null", "planted_dir", "planted_color", "real")
RNG = np.random.default_rng(20261219)
NB = 2000
LIGHT = ("alba", "semialba")
D19 = "/home/mjarnold/advent-of-claude-science/day19-color-forms/round1/results/preds_real.csv"

# ---- training: Flickr photos (Day 20 manifest), OrchidCLIP + flower-pixel features
M = list(csv.DictReader(open("../data/manifest.csv")))
z = np.load("../data/emb_transfer.npz")
F = np.load("/home/mjarnold/advent-work/audit-day20/science/fg_feats.npz")
assert [r["id"] for r in M] == list(z["id"]) == list(F["te_id"])
E = z["orchidclip"]
H = np.sqrt(np.clip(F["te"][:, :578], 0, None))
sp = np.array([r["species"] for r in M])
fm = np.array([r["form"] for r in M])
ow = np.array([r["owner"] for r in M])


def collapse(idx):
    """Drop near-duplicates (OrchidCLIP cosine > .95 to an earlier kept photo), in manifest order."""
    keep = []
    for i in idx:
        if not keep or (E[keep] @ E[i]).max() <= 0.95:
            keep.append(i)
    return np.array(keep, int)


def gmean(X, idx):
    return np.mean([X[idx[ow[idx] == o]].mean(0) for o in np.unique(ow[idx])], 0)


def unit(v):
    return v / np.linalg.norm(v)


SRC, DIR_E, DIR_H, NTRAIN = [], {}, {}, {}
for s in sorted(set(sp)):
    c = collapse(np.where((sp == s) & (fm == "coerulea"))[0])
    lt = collapse(np.where((sp == s) & np.isin(fm, LIGHT))[0])
    if (
        len(c) >= 30
        and len(lt) >= 10
        and len(set(ow[c])) >= 3
        and len(set(ow[lt])) >= 3
    ):
        SRC.append(s)
        DIR_E[s] = unit(gmean(E, c) - gmean(E, lt))
        DIR_H[s] = unit(gmean(H, c) - gmean(H, lt))
        NTRAIN[s] = (len(c), len(lt))

# ---- test: Day 19 round-1 AOS photos (already filtered against Flickr by dHash and cultivar name)
P = list(csv.DictReader(open(D19)))
zf = np.load("/home/mjarnold/advent-work/color-forms-family/data/emb_family.npz")
row = {i: k for k, i in enumerate(zf["id"])}
fa = np.load("fg_aos.npz")
assert list(fa["id"]) == [p["id"] for p in P]
EA = zf["orchidclip"][[row[p["id"]] for p in P]]
HA = np.sqrt(np.clip(fa["f"][:, :578], 0, None))
SA = fa["f"][
    :, 578:
]  # scalars: S cos h, S sin h, S, V, white, blue-violet, dark red-magenta, red-magenta
plants = {}
for k, p in enumerate(P):
    plants.setdefault((p["species"], p["plant"]), {"rows": [], "rec": p["recorded"]})[
        "rows"
    ].append(k)
TGT = {}
for (s, pl), v in plants.items():
    cls = (
        "coerulea"
        if v["rec"] == "coerulea"
        else ("light" if v["rec"] in LIGHT else None)
    )
    if cls:
        TGT.setdefault(s, {"coerulea": [], "light": []})[cls].append(v["rows"])
TGT = {s: v for s, v in TGT.items() if len(v["coerulea"]) >= 5 and len(v["light"]) >= 5}


def shared(D, t):
    return unit(np.mean([D[s] for s in SRC if s != t], 0))


SCORES = {}  # per target species: per plant (coerulea then light) score under each feature
for t, v in TGT.items():
    pl = v["coerulea"] + v["light"]
    we, wh = shared(DIR_E, t), shared(DIR_H, t)
    f = {
        "orchidclip": [EA[r].mean(0) @ we for r in pl],
        "flower_hist": [HA[r].mean(0) @ wh for r in pl],
        "blue_violet": [SA[r, 5].mean() for r in pl],
        "less_red_magenta": [-SA[r, 7].mean() for r in pl],
    }
    if t in DIR_E:
        f["orchidclip_own"] = [EA[r].mean(0) @ DIR_E[t] for r in pl]
    SCORES[t] = (
        {k: np.array(x) for k, x in f.items()},
        len(v["coerulea"]),
        len(v["light"]),
    )
COLOR = ("flower_hist", "blue_violet", "less_red_magenta")


def auc(pos, neg):
    r = rankdata(np.r_[pos, neg])
    return (r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def mean_A(lab, feat, idx=None):
    """lab[t]: bool array over that species' plants (True = coerulea). idx[t]: resampled plant indices."""
    out = []
    for t, (f, _, _) in SCORES.items():
        if feat not in f:
            continue
        i = idx[t] if idx else np.arange(len(lab[t]))
        y, x = lab[t][i], f[feat][i]
        out.append(auc(x[y], x[~y]))
    return float(np.mean(out))


def verdict(lab):
    A = {k: mean_A(lab, k) for k in ("orchidclip",) + COLOR}
    boots = []
    for _ in range(NB):
        idx = {}
        for t, (_, nc, nl) in SCORES.items():
            y = lab[t]
            idx[t] = np.r_[
                RNG.choice(np.where(y)[0], y.sum()),
                RNG.choice(np.where(~y)[0], (~y).sum()),
            ]
        a = mean_A(lab, "orchidclip", idx)
        boots.append((a, a - max(mean_A(lab, k, idx) for k in COLOR)))
    b = np.array(boots)
    ci_a, ci_d = (
        np.percentile(b[:, 0], [2.5, 97.5]),
        np.percentile(b[:, 1], [2.5, 97.5]),
    )
    if ci_a[0] <= 0.5:
        v = "NO SIGNAL"
    elif ci_d[0] > 0:
        v = "BEYOND COLOR"
    elif ci_d[1] < 0:
        v = "COLOR BETTER"
    else:
        v = "NOT SHOWN"
    return dict(
        A=A,
        A_ci=ci_a.tolist(),
        delta=A["orchidclip"] - max(A[k] for k in COLOR),
        delta_ci=ci_d.tolist(),
        verdict=v,
    )


def real_labels():
    return {
        t: np.r_[np.ones(nc, bool), np.zeros(nl, bool)]
        for t, (_, nc, nl) in SCORES.items()
    }


def planted(feat):
    lab = {}
    for t, (f, nc, nl) in SCORES.items():
        y = np.zeros(nc + nl, bool)
        y[np.argsort(-f[feat])[:nc]] = True
        lab[t] = y
    return lab


out = dict(
    mode=MODE,
    sources=SRC,
    n_train=NTRAIN,
    targets={t: dict(coerulea=nc, light=nl) for t, (_, nc, nl) in SCORES.items()},
)
if MODE == "null":
    NB = 300
    vs = [
        verdict({t: RNG.permutation(y) for t, y in real_labels().items()})
        for _ in range(100)
    ]
    out["null"] = dict(
        verdicts={
            k: sum(v["verdict"] == k for v in vs)
            for k in ("NO SIGNAL", "BEYOND COLOR", "NOT SHOWN", "COLOR BETTER")
        },
        mean_A=float(np.mean([v["A"]["orchidclip"] for v in vs])),
    )
elif MODE == "planted_dir":
    out["result"] = verdict(planted("orchidclip"))
elif MODE == "planted_color":
    out["result"] = verdict(planted("blue_violet"))
else:
    lab = real_labels()
    out["result"] = verdict(lab)
    out["per_species"] = {
        t: {k: float(auc(f[k][lab[t]], f[k][~lab[t]])) for k in f}
        for t, (f, _, _) in SCORES.items()
    }
    own = [t for t in out["per_species"] if "orchidclip_own" in out["per_species"][t]]
    out["own_vs_shared"] = {
        "targets": own,
        **{
            k: float(np.mean([out["per_species"][t][k] for t in own]))
            for k in ("orchidclip", "orchidclip_own")
        },
    }
if MODE == "real":
    white = {
        t: float(np.median(F["te"][(sp == t) & (fm == "coerulea"), 578 + 4]))
        for t in SCORES
    }
    pale = [t for t in SCORES if white[t] >= 0.40]
    out["type"] = {
        "white_median": white,
        "pale": float(np.mean([out["per_species"][t]["orchidclip"] for t in pale])),
        "hue": float(
            np.mean(
                [out["per_species"][t]["orchidclip"] for t in SCORES if t not in pale]
            )
        ),
    }
json.dump(out, open(f"results/{MODE}.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("per_species",)}, indent=1))
