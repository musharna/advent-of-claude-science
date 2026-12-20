"""Bootstrap (2,000; plants resampled within species x class, bar re-picked per resample, as the scorer) for
Δ = OrchidCLIP − color bar on alba-only and semialba-only contrasts; bar = prereg three, or + Flickr-trained color LR.
If emb_variants.npz exists, also scores grayscale / blurred photos on the same Flickr direction."""
import signal, sys, os, pickle
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
os.system("")  # noqa
feats = pickle.load(open("/tmp/one_coerulea_audit_feats.pkl", "rb"))
V = f"{BASE}/audit/emb_variants.npz"
if os.path.exists(V):
    v = np.load(V); assert list(v["id"]) == [p["id"] for p in P]
    print("orig variant vs emb_family cos min:", float((v["orig"] * EA).sum(1).min()))
    for t in TGT:
        w = shared(DIR_E, t)
        for p in feats[t]:
            for k in ("gray", "blur"): p["oc_" + k] = float(v[k][p["rows"]].mean(0) @ w)
RNG = np.random.default_rng(20261219)
PRE = ("flower_hist", "blue_violet", "less_red_magenta")
for sub, neg in (("all", LIGHT), ("alba", ("alba",)), ("semialba", ("semialba",))):
    D = {}
    for t in TGT:
        ps = [p for p in feats[t] if p["rec"] == "coerulea" or p["rec"] in neg]
        y = np.array([p["rec"] == "coerulea" for p in ps])
        if y.all() or not y.any(): continue
        D[t] = (y, {k: np.array([p[k] for p in ps]) for k in ps[0] if isinstance(ps[0][k], (float, np.floating))})
    def mA(k, idx=None):
        return np.mean([auc(f[k][(idx[t] if idx else slice(None))][y[(idx[t] if idx else slice(None))]],
                            f[k][(idx[t] if idx else slice(None))][~y[(idx[t] if idx else slice(None))]]) for t, (y, f) in D.items()])
    keys = ["orchidclip"] + list(PRE) + ["lr_color_flickr"] + [k for k in ("oc_gray", "oc_blur") if k in D[next(iter(D))][1]]
    pt = {k: mA(k) for k in keys}
    B = []
    for _ in range(2000):
        idx = {t: np.r_[RNG.choice(np.where(y)[0], y.sum()), RNG.choice(np.where(~y)[0], (~y).sum())] for t, (y, f) in D.items()}
        a = {k: mA(k, idx) for k in keys}
        B.append((a["orchidclip"] - max(a[k] for k in PRE), a["orchidclip"] - max(a[k] for k in PRE + ("lr_color_flickr",))))
    B = np.array(B)
    print(f"[{sub}] species {len(D)}, coerulea {sum(y.sum() for y, _ in D.values())}, light {sum((~y).sum() for y, _ in D.values())}; " +
          " ".join(f"{k} {x:.3f}" for k, x in pt.items()))
    print(f"   Δ vs prereg bar CI {np.round(np.percentile(B[:, 0], [2.5, 97.5]), 3)};  Δ vs bar+LR CI {np.round(np.percentile(B[:, 1], [2.5, 97.5]), 3)}")
