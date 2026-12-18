"""Day 20 audit follow-up: what the shuffled-label bar is. (a) recentre each direction on its own axis mean
(lip forms on lip-color rows only, petal forms on petal rows only) and redo real A + 100-shuffle bar; (b) Spearman of
the "any lip-color-named" direction with flower pallor on test plain photos; (c) color scalars on form-vs-other-forms.
Usage (cwd = purpurata-forms): python audit2.py FG_FEATS.npz OUT.json"""

import json
import signal
import sys

FG, OUT = sys.argv[1], sys.argv[2]
sys.argv = [
    "x",
    "transfer/data/emb_transfer.npz",
    "transfer/data/manifest.csv",
    "x.json",
    "real",
]
src = open("transfer/score_transfer.py").read()
exec(src[src.index("import collections") : src.index("\nR = {")])
signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(30 * 60)
from scipy.stats import spearmanr

REF = json.load(open("transfer/results/transfer_real.json"))
TESTED = [
    "alba",
    "coerulea",
    "rubra",
    "striata",
    "semialba",
    "flammea",
    "suave",
    "vinicolor",
]
X = l2(E["orchidclip"].astype(np.float64))
O = {}


def dirs_axis(y=None):
    out = {}
    for fm, (ax, c) in MAP.items():
        yy = YTR[ax] if y is None else y[ax]
        rows = IDX[ax][yy == c]
        out[fm] = l2(gb(X, rows) - gb(X, IDX[ax])) if len(rows) else None
    return out


# positive control: the published rule reproduces published A
for fm in TESTED:
    assert (
        abs(
            form_auc(
                XT["orchidclip"] @ D["orchidclip"][0][fm],
                fm,
                REF["forms"][fm]["species"],
            )
            - REF["forms"][fm]["orchidclip"]["A"]
        )
        < 1e-9
    )
d1 = dirs_axis()
rng = np.random.default_rng(2)
perm = {fm: [] for fm in TESTED}
for _ in range(100):
    y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
    dp = dirs_axis(y)
    for fm in TESTED:
        perm[fm].append(
            form_auc(XT["orchidclip"] @ dp[fm], fm, REF["forms"][fm]["species"])
        )
O["a_axis_centred"] = {}
for fm in TESTED:
    us = REF["forms"][fm]["species"]
    O["a_axis_centred"][fm] = dict(
        A=round(form_auc(XT["orchidclip"] @ d1[fm], fm, us), 3),
        perm_mean=round(float(np.mean(perm[fm])), 3),
        perm_q95=round(float(np.percentile(perm[fm], 95)), 3),
        published_A=round(REF["forms"][fm]["orchidclip"]["A"], 3),
        published_perm_mean=round(REF["forms"][fm]["orchidclip"]["perm_mean"], 3),
        published_q95=round(REF["forms"][fm]["orchidclip"]["perm_q95"], 3),
    )
    print("a", fm, O["a_axis_centred"][fm], flush=True)

# (b) what the generic offset is
m_all = gb(X, ALL)
gen = l2(gb(X, IDX["lipcolor"]) - m_all)
Z = np.load(FG)
assert list(Z["te_id"]) == [t["id"] for t in T]
sc_names = [
    "hue_cos_s",
    "hue_sin_s",
    "mean_S",
    "mean_V",
    "white_frac",
    "blueviolet_frac",
    "darkred_frac",
    "redmag_frac",
]
pl = neg_all
g = XT["orchidclip"] @ gen
O["b_generic_vs_color_on_plain"] = {
    n: round(float(spearmanr(g[pl], Z["te"][pl, 578 + k]).statistic), 3)
    for k, n in enumerate(sc_names)
}
# training side: generic offset = lip-color rows vs petal rows; which forms dominate each?
O["b_train_counts"] = {
    ax: dict(zip(*np.unique(YTR[ax], return_counts=True))) for ax in YTR
}
print("b", O["b_generic_vs_color_on_plain"], flush=True)

# (c) color scalars, form vs other named forms in the same species
mu, sd = Z["tr"][:, 578:].mean(0), Z["tr"][:, 578:].std(0) + 1e-9
Xs = np.full((len(man), 8), np.nan)
Xs[Z["tr_i"]] = (Z["tr"][:, 578:] - mu) / sd
ms = gb(Xs, ALL)
XTs = (Z["te"][:, 578:] - mu) / sd
O["c_vs_other_forms_scalars"] = {}
for fm in ("alba", "coerulea", "rubra", "semialba", "striata"):
    ax, c = MAP[fm]
    w = l2(gb(Xs, IDX[ax][YTR[ax] == c]) - ms)
    wo = D["orchidclip"][0][fm]
    us = []
    for s in np.unique(sp):
        p = np.where((sp == s) & (form == fm))[0]
        n = np.where((sp == s) & np.isin(form, [x for x in TESTED if x != fm]))[0]
        if len(p) >= 5 and len(np.unique(owner[p])) >= 2 and len(n) >= 5:
            us.append((p, n))
    a_o = np.mean(
        [auc((XT["orchidclip"] @ wo)[p], (XT["orchidclip"] @ wo)[n]) for p, n in us]
    )
    a_s = np.mean([auc((XTs @ w)[p], (XTs @ w)[n]) for p, n in us])
    O["c_vs_other_forms_scalars"][fm] = dict(
        orchidclip=round(float(a_o), 3),
        color_scalars=round(float(a_s), 3),
        n_units=len(us),
    )
    print("c", fm, O["c_vs_other_forms_scalars"][fm], flush=True)
json.dump(
    O,
    open(OUT, "w"),
    indent=1,
    default=lambda v: v.item() if hasattr(v, "item") else str(v),
)
print("wrote", OUT)
