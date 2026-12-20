"""(5c) Same scorer rule on stock BioCLIP 2 and on whole-image HSV histograms (global 192, 3x3 grid 432; sqrt), plus
LR (Flickr sources s != t) on whole-image histograms. By light subset."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
ia = [row[p["id"]] for p in P]
FEATS = {"bioclip2": (z["bioclip2"], zf["bioclip2"][ia]),
         "hsv_global": (np.sqrt(z["hist_global"]), np.sqrt(zf["hist_global"][ia])),
         "hsv_grid": (np.sqrt(z["hist_grid"]), np.sqrt(zf["hist_grid"][ia]))}
for name, (XF, XA) in FEATS.items():
    D = {s: unit(gmean(XF, CIDX[s]) - gmean(XF, LIDX[s])) for s in SRC}
    out = {k: [] for k in ("dir_all", "dir_alba", "dir_semi", "lr_all", "lr_alba", "lr_semi")}
    for t in TGT:
        w = unit(np.mean([D[s] for s in SRC if s != t], 0))
        tr = np.r_[np.concatenate([CIDX[s] for s in SRC if s != t]), np.concatenate([LIDX[s] for s in SRC if s != t])]
        y = np.r_[np.ones(sum(len(CIDX[s]) for s in SRC if s != t)), np.zeros(sum(len(LIDX[s]) for s in SRC if s != t))]
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, class_weight="balanced", max_iter=3000)).fit(XF[tr], y)
        ps = [p for p in PL if p["species"] == t]
        for lab, f in (("dir", lambda r: XA[r].mean(0) @ w), ("lr", lambda r: m.decision_function(XA[r]).mean())):
            sc = [f(p["rows"]) for p in ps]
            for k, neg in (("all", LIGHT), ("alba", ("alba",)), ("semi", ("semialba",))):
                out[f"{lab}_{k}"].append(auc([s for s, p in zip(sc, ps) if p["rec"] == "coerulea"], [s for s, p in zip(sc, ps) if p["rec"] in neg]))
    print(f"{name:10s} " + "  ".join(f"{k} {np.nanmean(v):.3f}" for k, v in out.items()))
