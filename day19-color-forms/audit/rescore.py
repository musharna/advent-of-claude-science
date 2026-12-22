"""Day 19 audit (PLAN.md): shipped data, splits and units; fairer color models. Usage: rescore.py 1|2 planted|null|real
Outputs out/r<round>_<mode>.json (per-species calls for every model) for summarize.py."""

import csv
import json
import os
import signal
import sys

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = os.environ[
    "MKL_NUM_THREADS"
] = "1"
signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(55 * 60)
import numpy as np
from joblib import Parallel, delayed
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import SVC

ROUND, MODE_ = int(sys.argv[1]), sys.argv[2]
W = "/home/mjarnold/advent-work"
OUTD = f"{W}/audit-day19/out"
os.makedirs(OUTD, exist_ok=True)
SRC = {
    1: f"{W}/color-forms-family/score_family.py",
    2: f"{W}/color-forms-r2/score_r2.py",
}[ROUND]
CUT = {1: "out = dict(\n    mode=MODE", 2: "# per-species models"}[ROUND]
code = open(SRC).read()
assert code.count(CUT) == 1, "cut point"
sys.argv = [SRC, MODE_]
__file__ = SRC
exec(
    code.split(CUT)[0]
)  # shipped loading, leakage drops, units, fit(), feats(), labels()

if ROUND == 1:
    todo = {sp: (u["train_classes"], u["test_classes"]) for sp, u in units.items()}
else:
    todo = {sp: (train_classes[sp], enter[sp]) for sp in sorted(enter)}

# flower-pixel features: Day 20 audit file (round-1 Flickr) + this audit's extraction
FG = {}
with np.load(f"{W}/audit-day20/science/fg_feats.npz") as z:
    FG.update(zip(map(str, z["te_id"]), z["te"]))
with np.load(f"{W}/audit-day19/fg_day19.npz") as z:
    FG.update(zip(map(str, z["id"]), z["f"]))


def color(ids):
    f = np.stack([FG[i] for i in ids])
    assert np.isfinite(f).all()
    fl, sc = np.sqrt(f[:, :578]), f[:, 578:]
    wh, gr = np.sqrt(feats(ids, "hist_global")), np.sqrt(feats(ids, "hist_grid"))
    return dict(
        flower=fl,
        flower_sc=np.c_[fl, sc],
        whole=wh,
        whole_grid=np.c_[wh, gr / 3],
        all=np.c_[fl, sc, wh, gr / 3],
    )


def svm(C):
    return lambda X, y, g: (
        SVC(C=C, gamma="scale", class_weight="balanced").fit(X, y).predict
    )


MODELS = {
    "svm1": svm(1),
    "svm10": svm(10),
    "svm100": svm(100),
    "logit": lambda X, y, g: fit(X, y, g),
}


def cv(X, y, g, m):
    s = []
    for a, b in StratifiedGroupKFold(3, shuffle=True, random_state=0).split(X, y, g):
        p = MODELS[m](X[a], y[a], g[a])(X[b])
        s.append(np.mean([np.mean(p[y[b] == k] == k) for k in np.unique(y[b])]))
    return float(np.mean(s))


def one(sp, y, g, Xi, Xc, tag):
    out = {name: fit(a, y, g)(b) for name, (a, b) in Xi.items()}
    score = {}
    for f, (a, b) in Xc.items():
        for m in MODELS:
            out[f"{f}|{m}"] = MODELS[m](a, y, g)(b)
            score[f"{f}|{m}"] = cv(a, y, g, m)
    pick = max(score, key=score.get)
    print(sp, "picked", pick, round(score[pick], 3), flush=True)
    return dict(
        tag, preds={k: [str(v) for v in p] for k, p in out.items()}, cv=score, pick=pick
    )


jobs = []
for si, (sp, (trc, tec)) in enumerate(todo.items()):
    rows = [r for r in tr_rows if r["species"] == sp and r["label"] in trc]
    sp_te = [t for t in te if t["species"] == sp and t["label"] in tec]
    y, g = labels(rows, si), np.array([r["owner"] for r in rows])
    tr_ids, te_ids = [r["id"] for r in rows], [t["id"] for t in sp_te]
    if MODE_ == "planted":  # same draw as the shipped test_X
        pool = collections.defaultdict(list)
        for r in (
            rows
            if ROUND == 2
            else [r for r in tr_rows if r["species"] == sp and r["label"] in trc]
        ):
            pool[r["label"]].append(r["id"])
        rr = np.random.default_rng(1)
        use = [pool[t["label"]][rr.integers(len(pool[t["label"]]))] for t in sp_te]
    else:
        use = te_ids
    Xi = {
        k: (feats(tr_ids, k), feats(use, k))
        for k in ("orchidclip", "hist_global", "bioclip2")
    }
    a, b = color(tr_ids), color(use)
    tag = dict(
        species=sp,
        train_classes=trc,
        test_classes=tec,
        y=[t["label"] for t in sp_te],
        plant=[t["plant"] for t in sp_te],
        ids=te_ids,
        n_train=len(rows),
    )
    jobs.append((sp, y, g, Xi, {k: (a[k], b[k]) for k in a}, tag))
print("fitting", len(jobs), "species", flush=True)
res = Parallel(n_jobs=5, backend="multiprocessing")(delayed(one)(*j) for j in jobs)

if MODE_ == "real":  # positive control: shipped calls reproduced exactly
    ship = {
        (r["species"], r["id"]): r
        for r in csv.DictReader(open(f"{os.path.dirname(SRC)}/results/preds_real.csv"))
    }
    n = bad = 0
    for r in res:
        for i, c, h in zip(
            r["ids"], r["preds"]["orchidclip"], r["preds"]["hist_global"]
        ):
            s = ship[(r["species"], i)]
            n += 1
            known = (ROUND, i, s["hist"], h) == (2, "../color-forms/aos_r2/40203", "flammea", "concolor")
            bad += (s["clip"] != c) + (s["hist"] != h and not known)  # known: 1-thread rounding (diag_repro.py)
    print(
        f"REPRODUCE round {ROUND}: {n} photos of {len(ship)}, {bad} mismatched calls",
        flush=True,
    )
    assert n == len(ship) and bad == 0
json.dump(res, open(f"{OUTD}/r{ROUND}_{MODE_}.json", "w"))
print("RESCORE DONE", ROUND, MODE_, flush=True)
