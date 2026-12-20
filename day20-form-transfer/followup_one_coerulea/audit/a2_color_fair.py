"""(5) Is the color bar fair? Every flower-pixel scalar (either sign; sign fixed by Flickr source species, not AOS),
plus logistic regression on Flickr flower features (LOSO over source species, same light-vs-coerulea contrast),
plus an AOS-internal leave-one-plant-out color oracle (upper bound, unfair to the embedding). Per subset of the light class."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
NAMES = ["Scos", "Ssin", "sat", "val", "white", "blue_violet", "dark_rm", "red_magenta"]
# sign of each scalar from Flickr sources only (mean over source species of within-species AUC coerulea vs light)
sign = {}
for j, n in enumerate(NAMES):
    a = np.mean([auc(S[CIDX[s], j], S[LIDX[s], j]) for s in SRC]); sign[n] = 1 if a >= .5 else -1
    print(f"Flickr-source A for +{n:12s} {a:.3f} -> sign {sign[n]:+d}")
def lr(): return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, class_weight="balanced", max_iter=3000))
XF = np.c_[H, S]; XA = np.c_[HA, SA]
feats = {}
for t in TGT:
    ps = plant_scores(t)
    tr = np.r_[np.concatenate([CIDX[s] for s in SRC if s != t]), np.concatenate([LIDX[s] for s in SRC if s != t])]
    y = np.r_[np.ones(sum(len(CIDX[s]) for s in SRC if s != t)), np.zeros(sum(len(LIDX[s]) for s in SRC if s != t))]
    m1 = lr().fit(XF[tr], y); m2 = lr().fit(S[tr], y); m3 = lr().fit(E[tr], y)
    for p in ps:
        r = p["rows"]
        for j, n in enumerate(NAMES): p["s_" + n] = sign[n] * SA[r, j].mean()
        p["lr_color_flickr"] = m1.decision_function(XA[r]).mean()
        p["lr_scalars_flickr"] = m2.decision_function(SA[r]).mean()
        p["lr_orchidclip_flickr"] = m3.decision_function(EA[r]).mean()
    feats[t] = ps
# AOS-internal color oracle: leave-one-plant-out LR on scalars, pooled over the 8 targets (species one-hot added)
allp = [p for t in TGT for p in feats[t]]
Xo = np.array([np.r_[SA[p["rows"]].mean(0), [p["species"] == t for t in TGT]] for p in allp], float)
yo = np.array([p["rec"] == "coerulea" for p in allp])
Xh = np.array([np.r_[HA[p["rows"]].mean(0), SA[p["rows"]].mean(0)] for p in allp])
for i, p in enumerate(allp):
    m = np.arange(len(allp)) != i
    p["oracle_scalars_aos_lopo"] = lr().fit(Xo[m], yo[m]).decision_function(Xo[i:i+1])[0]
    p["oracle_hist_aos_lopo"] = lr().fit(Xh[m], yo[m]).decision_function(Xh[i:i+1])[0]
keys = ["orchidclip", "flower_hist", "blue_violet", "less_red_magenta"] + ["s_" + n for n in NAMES] + \
       ["lr_color_flickr", "lr_scalars_flickr", "lr_orchidclip_flickr", "oracle_scalars_aos_lopo", "oracle_hist_aos_lopo"]
print(f"\n{'feature':24s} {'all':>6s} {'alba':>6s} {'semi':>6s}   per-species(all)")
for k in keys:
    out = []
    for neg in (LIGHT, ("alba",), ("semialba",)):
        v = [auc([p[k] for p in feats[t] if p["rec"] == "coerulea"], [p[k] for p in feats[t] if p["rec"] in neg]) for t in TGT]
        out.append(v)
    print(f"{k:24s} " + " ".join(f"{np.nanmean(v):6.3f}" for v in out) + "   " + " ".join(f"{x:.2f}" for x in out[0]))
import pickle; pickle.dump(feats, open("/tmp/one_coerulea_audit_feats.pkl", "wb"))
