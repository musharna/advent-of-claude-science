"""Find the round-2 call that differs from preds_real.csv, and test whether BLAS threading explains it.
Usage: diag_repro.py THREADS [species]"""
import os, sys, csv, signal
T = sys.argv[1]
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ[v] = T
signal.signal(signal.SIGALRM, lambda *_: sys.exit(2)); signal.alarm(110)
only = sys.argv[2] if len(sys.argv) > 2 else None
SRC = "/home/mjarnold/advent-work/color-forms-r2/score_r2.py"
sys.argv = [SRC, "real"]; __file__ = SRC
exec(open(SRC).read().split("# per-species models")[0])
from joblib import Parallel, delayed
ship = {(r["species"], r["id"]): r for r in csv.DictReader(open(f"{HERE}/results/preds_real.csv"))}
def one(sp, Xa, y, g, Xb, name, t):
    p = fit(Xa, y, g)(Xb)
    out = []
    for i, (tt, q) in enumerate(zip(t, p)):
        s = ship[(sp, tt["id"])][name]
        if s != q: out.append((sp, name, tt["id"], tt["label"], "shipped", s, "here", str(q)))
    return out
J = []
for si, sp in enumerate(sorted(enter)):
    if only and sp != only: continue
    rows = [r for r in tr_rows if r["species"] == sp and r["label"] in train_classes[sp]]
    t = [x for x in te if x["species"] == sp and x["label"] in enter[sp]]
    y, g = labels(rows, si), np.array([r["owner"] for r in rows])
    for key, name in (("orchidclip", "clip"), ("hist_global", "hist")):
        J.append((sp, feats([r["id"] for r in rows], key), y, g, feats([x["id"] for x in t], key), name, t))
n = 1 if only else 6
R = [one(*j) for j in J] if n == 1 else Parallel(n_jobs=n, backend="multiprocessing")(delayed(one)(*j) for j in J)
print("threads", T, only or "all", "mismatches:", [m for r in R for m in r])
