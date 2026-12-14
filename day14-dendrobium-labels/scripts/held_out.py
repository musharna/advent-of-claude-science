# Held-out checks 5-6 of PREREG Amendment 1 on pilot MATCH runs other than the 6 control runs.
# In: data/pilot_runs.tsv, counts/. Out: results/held_out.txt. Run: python -I scripts/held_out.py
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
CTRL = {"SRR32941079", "SRR32941086", "SRR18178398", "SRR36843456", "SRR32941099", "SRR32941107"}
out = open(f"{D}/results/held_out.txt", "w")


def say(*a):
    print(*a)
    print(*a, file=out, flush=True)


rows = [l.split("\t") for l in open(f"{D}/data/pilot_runs.tsv").read().splitlines()[1:]]
c5 = {"WGS": [0, 0], "RNA-Seq": [0, 0]}
c6 = {"WGS": [0, 0], "RNA-Seq": [0, 0]}
for r in rows:
    run, lab, typ = r[0], call.label_name("Dendrobium " + r[1]), r[2]
    if run in CTRL or not os.path.exists(f"{D}/counts/{run}.counts.tsv"):
        continue
    C = call.read_counts(f"{D}/counts/{run}.counts.tsv")
    o = call.classify(C, lab, 500)
    if o["call"] != "MATCH":
        continue
    x = call.classify(C, lab, 500, exclude={o["best_acc"]})
    c5[typ][0] += x["call"] == "MISMATCH"
    c5[typ][1] += 1
    # nearest other species with >= 100 fixed sites
    recs = list(call.OK)
    dis, _ = call.discordance(C, recs)
    wrong, k = None, 0
    for i in np.argsort(dis, kind="stable"):
        s = call.SP[call.ACC[recs[i]]]
        if s == o["best"]:
            continue
        f, k = call.pair_fixed(C, recs, o["best"], s)
        if k >= call.MIN_DIAG:
            wrong = s
            break
    if wrong is None:
        say(run, typ, lab, "| 5:", x["call"], "| 6: no species with >= 100 fixed sites")
        continue
    y = call.classify(C, wrong, 500)
    c6[typ][0] += y["call"] == "MISMATCH"
    c6[typ][1] += 1
    say(run, typ, lab, "| 5:", x["call"], x["best"], "| 6: as", wrong, "->", y["call"],
        round(y.get("f_label") or -1, 3), y.get("n_label"))
say("Check 5 (no MISMATCH):", c5, "PASS" if sum(v[0] for v in c5.values()) == 0 else "FAIL")
m, n = sum(v[0] for v in c6.values()), sum(v[1] for v in c6.values())
say("Check 6 (>= 80% MISMATCH):", c6, f"{m}/{n}", "PASS" if n and m / n >= 0.8 else "FAIL")
