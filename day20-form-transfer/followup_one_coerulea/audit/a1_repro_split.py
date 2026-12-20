"""(0) reproduce real.json per-species A; (2) split light into alba-only / semialba-only."""
import signal, sys, json
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
FE = ("orchidclip", "flower_hist", "blue_violet", "less_red_magenta")
real = json.load(open(f"{BASE}/results/real.json"))["per_species"]
res = {k: {f: [] for f in FE} for k in ("all", "alba", "semialba")}
for t in TGT:
    ps = plant_scores(t)
    na = sum(p["rec"] == "alba" for p in ps); ns = sum(p["rec"] == "semialba" for p in ps); nc = sum(p["rec"] == "coerulea" for p in ps)
    line = [f"{t[:14]:14s} c{nc:2d} a{na:2d} s{ns:2d}"]
    for k, neg in (("all", LIGHT), ("alba", ("alba",)), ("semialba", ("semialba",))):
        for f in FE:
            a = auc([p[f] for p in ps if p["rec"] == "coerulea"], [p[f] for p in ps if p["rec"] in neg])
            res[k][f].append(a)
            if k == "all": assert abs(a - real[t][f]) < 1e-6, (t, f, a, real[t][f])
        line.append(k + ":" + " ".join(f"{res[k][f][-1]:.2f}" for f in FE))
    print(" | ".join(line))
print("reproduced real.json per-species A: OK")
for k in res:
    for f in FE:
        v = np.array(res[k][f]); ok = ~np.isnan(v)
        print(f"{k:9s} {f:17s} mean A over {ok.sum()} species = {np.nanmean(v):.3f}")
