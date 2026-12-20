"""(4) Leakage: OrchidCLIP nearest-neighbor cosine of every AOS test photo to every Flickr manifest photo, and to the
training photos that actually build w_t (sources s != t, collapsed coerulea + light). Rescore after dropping near matches."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
print("norms", np.linalg.norm(E[:3], axis=1), np.linalg.norm(EA[:3], axis=1))
rows = sorted({r for p in PL for r in p["rows"]})
C = EA[rows] @ E.T
mx = C.max(1); arg = C.argmax(1)
print("AOS test photos:", len(rows), " max cos to any Flickr photo: quantiles", np.round(np.quantile(mx, [.5, .9, .99, 1]), 3))
for th in (.90, .93, .95):
    print(f"  >{th}: {(mx > th).sum()} photos")
for k in np.argsort(-mx)[:8]:
    i = rows[k]; j = arg[k]
    print(f"  {mx[k]:.3f} AOS {P[i]['id']} {P[i]['species']} {P[i]['recorded']} -> Flickr {M[j]['id']} {sp[j]} {fm[j]} owner {ow[j]}")
# nearest within the photos that build w_t
tr_mx = {}
for t in TGT:
    tr = np.r_[np.concatenate([CIDX[s] for s in SRC if s != t]), np.concatenate([LIDX[s] for s in SRC if s != t])]
    for p in PL:
        if p["species"] == t:
            for r in p["rows"]: tr_mx[r] = (EA[r] @ E[tr].T).max()
v = np.array(list(tr_mx.values()))
print("max cos to w_t training photos: quantiles", np.round(np.quantile(v, [.5, .9, .99, 1]), 3), " >0.9:", (v > .9).sum())
# same-species NN (relevant to orchidclip_own and any Flickr copy of the plant)
own = {r: (EA[r] @ E[sp == P[r]["species"]].T).max() for r in tr_mx}
v2 = np.array(list(own.values())); print("max cos to same-species Flickr photos: quantiles", np.round(np.quantile(v2, [.5, .9, .99, 1]), 3), " >0.9:", (v2 > .9).sum())
# rescore dropping plants with any photo > .90 to any Flickr photo
bad = {rows[k] for k in np.where(mx > .90)[0]}
A = []
for t in TGT:
    we = shared(DIR_E, t); ps = [p for p in PL if p["species"] == t and not set(p["rows"]) & bad]
    A.append(auc([EA[p["rows"]].mean(0) @ we for p in ps if p["rec"] == "coerulea"], [EA[p["rows"]].mean(0) @ we for p in ps if p["rec"] != "coerulea"]))
print(f"drop plants with a photo >.90 to Flickr ({len(bad)} photos): mean A {np.nanmean(A):.3f}", np.round(A, 2))
# reference: typical within-Flickr same-species cross-photographer NN cosine (what 'similar but different plant' looks like)
i = np.where(sp == "Cattleya walkeriana")[0][:300]; G = E[i] @ E[i].T; np.fill_diagonal(G, -1)
diff = ow[i][:, None] != ow[i][None]; print("Flickr walkeriana NN cosine across photographers, median", np.round(np.median(np.where(diff, G, -1).max(1)), 3))
