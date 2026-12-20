"""(1) Flickr vs AOS like-for-like: the exact scorer rule (w_t = unit mean of source directions s != t) scored on target
t's own collapsed Flickr photos, coerulea vs light, by light subset; plus AOS per-photo (not per-plant) AUC."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
def run(tset, label):
    R = {k: {f: [] for f in ("orchidclip", "flower_hist", "blue_violet")} for k in ("all", "alba", "semialba")}
    comp = []
    for t in tset:
        we, wh = shared(DIR_E, t), shared(DIR_H, t)
        c, lt = CIDX[t], LIDX[t]
        comp.append((len(c), (fm[lt] == "alba").sum(), (fm[lt] == "semialba").sum()))
        for k, neg in (("all", LIGHT), ("alba", ("alba",)), ("semialba", ("semialba",))):
            l2 = lt[np.isin(fm[lt], neg)]
            for f, x in (("orchidclip", E @ we), ("flower_hist", H @ wh), ("blue_violet", S[:, 5])):
                R[k][f].append(auc(x[c], x[l2]))
    print(f"== Flickr photos, {label}: n species {len(tset)}; coerulea {sum(a for a,_,_ in comp)}, alba {sum(b for _,b,_ in comp)}, semialba {sum(c for _,_,c in comp)}")
    for k in R:
        print(f"  {k:9s} " + "  ".join(f"{f} {np.nanmean(v):.3f} (n={np.sum(~np.isnan(v))})" for f, v in R[k].items()))
    return R
R = run(SRC, "all 14 source species (each held out)")
for t, a, b in zip(SRC, R["all"]["orchidclip"], R["all"]["flower_hist"]):
    print(f"    {t:26s} oc {a:.3f} hist {b:.3f}")
run([t for t in SRC if t in TGT], "the 8 AOS target species")
# AOS per photo
pp = {k: [] for k in ("orchidclip", "blue_violet")}
for t in TGT:
    we = shared(DIR_E, t); ps = [p for p in PL if p["species"] == t]
    cr = [r for p in ps if p["rec"] == "coerulea" for r in p["rows"]]; lr_ = [r for p in ps if p["rec"] != "coerulea" for r in p["rows"]]
    x = EA @ we; pp["orchidclip"].append(auc(x[cr], x[lr_])); pp["blue_violet"].append(auc(SA[cr, 5], SA[lr_, 5]))
print("AOS per-photo mean A:", {k: round(float(np.mean(v)), 3) for k, v in pp.items()},
      "photos/plant:", round(np.mean([len(p["rows"]) for p in PL]), 2))
