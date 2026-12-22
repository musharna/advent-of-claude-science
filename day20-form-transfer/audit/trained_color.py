"""Stronger color control for the main test: color classifiers trained on C. purpurata (form vs its other labeled photos),
feature and model picked by 3-fold photographer CV on C. purpurata, scored on the other species like the direction.
Rule fixed before scoring: the direction beats trained color if the 95% CI of the difference is above 0.
Controls: AUC on held-out C. purpurata photographers (cv), and the same fit on shuffled form labels (shuffled).
Usage (cwd = purpurata-forms): python trained_color.py FG_FEATS.npz OUT.json FORM"""

import os
import sys

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "2"
HERE = os.path.dirname(os.path.abspath(__file__))
OUTP, FORM = sys.argv[2], sys.argv[3]
setup = open(f"{HERE}/audit.py").read()
exec(setup[: setup.index("# ---------- 1. fair color baseline")])
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import SVC

tr = IDX["lipcolor"]
tr = tr[np.isfinite(FULL["fg_raw"][tr, 0])]
y = np.array([man[i]["lipcolor"] for i in tr]) == MAP[FORM][1]
g = own_tr[tr]
root = (
    np.sqrt(np.clip(E["hist_global"][tr].astype(float), 0, None)),
    np.sqrt(np.clip(ET["hist_global"][ok].astype(float), 0, None)),
)
flower = FULL["fg_sqrt"][tr], XT["fg_sqrt"]
scal = FULL["fg_scal"][tr], XT["fg_scal"]
whole = l2(root[0]), l2(root[1])
FEATURES = {
    "flower": flower,
    "flower_sc": (np.c_[flower[0], scal[0] / 8], np.c_[flower[1], scal[1] / 8]),
    "scalars": scal,
    "whole": whole,
    "all": (np.c_[flower[0], scal[0] / 8, whole[0]], np.c_[flower[1], scal[1] / 8, whole[1]]),
}
MODELS = {f"svm{C}": SVC(C=C, gamma="scale", class_weight="balanced") for C in (1, 10, 100)}
MODELS["logit"] = LogisticRegression(C=10, class_weight="balanced", max_iter=2000)


def cv(X, yy, m):
    s = []
    for a, b in StratifiedGroupKFold(3, shuffle=True, random_state=0).split(X, yy, g):
        d = m.fit(X[a], yy[a]).decision_function(X[b])
        s.append(auc(d[yy[b]], d[~yy[b]]))
    return float(np.mean(s))


us = UN[FORM]
score = {(f, m): cv(FEATURES[f][0], y, MODELS[m]) for f in FEATURES for m in MODELS}
f, m = pick = max(score, key=score.get)
scs = {"direction": XT["orchidclip"] @ DIR["orchidclip"][FORM]}
scs["trained_color"] = MODELS[m].fit(FEATURES[f][0], y).decision_function(FEATURES[f][1])
for k in ("fg_raw", "fg_sqrt", "fg_scal"):
    scs[k] = XT[k] @ DIR[k][FORM]
every = {f"{a}|{b}": A_of(MODELS[b].fit(FEATURES[a][0], y).decision_function(FEATURES[a][1]), us) for a, b in score}
best = max(every, key=every.get)  # picked on the test photos: biased toward color on purpose
a, b = best.split("|")
scs["best_on_test"] = MODELS[b].fit(FEATURES[a][0], y).decision_function(FEATURES[a][1])
ys = np.random.default_rng(0).permutation(y)
shuf = A_of(MODELS[m].fit(FEATURES[f][0], ys).decision_function(FEATURES[f][1]), us)
B = boot_delta(scs, us)


def ci(v):
    return [round(float(q), 4) for q in np.percentile(v, [2.5, 97.5])]


def gain(k):
    return [round(A_of(scs["direction"], us) - A_of(scs[k], us), 4)] + ci(B["direction"] - B[k])


def across_species(k):
    """Species where the direction leads, and the 95% CI of the mean gain when species are resampled."""
    d = np.array([auc(scs["direction"][p], scs["direction"][n]) - auc(scs[k][p], scs[k][n]) for _, p, n in us])
    draws = np.random.default_rng(3).choice(d, (5000, len(d))).mean(1)
    return dict(leads_in=int((d > 0).sum()), ci=ci(draws))


R = dict(
    form=FORM,
    n_species=len(us),
    n_train=[int(y.sum()), int((~y).sum())],
    pick="|".join(pick),
    cv=round(score[pick], 4),
    best_on_test=best,
    shuffled=round(shuf, 4),
    A={k: [round(A_of(v, us), 4)] + ci(B[k]) for k, v in scs.items()},
    delta={k: gain(k) for k in scs if k != "direction"},
    across_species={k: across_species(k) for k in scs if k != "direction"},
)
json.dump(R, open(OUTP, "w"), indent=1)
print(json.dumps(R), flush=True)
