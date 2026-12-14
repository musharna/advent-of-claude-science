# Controls 1-4 of PREREG.md: own species, depth (sets N_min), leave one out (real and simulated), label swap.
# In: counts/<run>.counts.tsv for the 6 control runs, controls/sim/<acc>.counts.tsv, data/sim_list.txt.
# Out: results/controls.txt, results/controls_sim.tsv. Run: python -I scripts/controls.py
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
random.seed(20261212)
LEVELS = [50, 100, 150, 200, 300, 500]
RUNS = {
    "SRR32941079": "Dendrobium aduncum",
    "SRR32941086": "Dendrobium falconeri",
    "SRR18178398": "Dendrobium sinense",
    "SRR36843456": "Dendrobium brymerianum",
    "SRR32941099": "Dendrobium chrysotoxum",
    "SRR32941107": "Dendrobium capillipes",
}
out = open(f"{D}/results/controls.txt", "w")


def say(*a):
    print(*a)
    print(*a, file=out, flush=True)


def subsample(C, n_sites, depth=call.MIN):
    # n random sites with >= depth reads, each cut to `depth` reads drawn without replacement
    ok = np.nonzero(C.sum(1) >= depth)[0]
    pick = random.sample(list(ok), min(n_sites, len(ok)))
    S = np.zeros_like(C)
    for i in pick:
        pool = [b for b in range(4) for _ in range(C[i, b])]
        for b in random.sample(pool, depth):
            S[i, b] += 1
    return S


cnt = {r: call.read_counts(f"{D}/counts/{r}.counts.tsv") for r in RUNS}
lab = {r: call.label_name(s) for r, s in RUNS.items()}

say("== Control 1: own species, full depth")
full = {}
c1 = True
for r in RUNS:
    o = full[r] = call.classify(cnt[r], lab[r], 0)
    c1 &= o["call"] == "MATCH"
    say(
        r,
        lab[r],
        o["call"],
        o["best_acc"],
        o["best_dis"],
        o["n_cov"],
        "next",
        o.get("next_sp"),
    )
say("Control 1", "PASS" if c1 else "FAIL")

say("== Control 2: depth, 3 reads per site, 20 draws x 6 runs")
n_min = None
for n in LEVELS:
    calls = [
        call.classify(subsample(cnt[r], n), lab[r], 0)["call"]
        for r in RUNS
        for _ in range(20)
    ]
    say(
        n,
        "MATCH",
        calls.count("MATCH"),
        "/",
        len(calls),
        {c: calls.count(c) for c in set(calls)},
    )
    if n_min is None and calls.count("MATCH") == len(calls):
        n_min = n
say("N_min =", n_min)
if n_min is None:
    say("Control 2 FAIL: no level reached 120/120")
    sys.exit(1)

say("== Control 3a: real runs, best record removed, full depth")
c3 = True
for r in RUNS:
    o = call.classify(cnt[r], lab[r], n_min, exclude={full[r]["best_acc"]})
    c3 &= o["call"] != "MISMATCH"
    say(
        r,
        lab[r],
        "without",
        full[r]["best_acc"],
        "->",
        o["call"],
        o["best"],
        o["best_dis"],
        o.get("f_label"),
    )

say(
    "== Control 3b: simulated reads per record, record removed, full depth + 10 draws at N_min"
)
sim = open(f"{D}/results/controls_sim.tsv", "w")
sim.write("acc\tspecies\tfull_call\tfull_best\tfull_dis\tdraw_calls\n")
bad = []
for a in open(f"{D}/data/sim_list.txt").read().split():
    C = call.read_counts(f"{D}/controls/sim/{a}.counts.tsv")
    sp = call.SP[a]
    f = call.classify(C, sp, n_min, exclude={a})
    d = [
        call.classify(subsample(C, n_min), sp, 0, exclude={a})["call"]
        for _ in range(10)
    ]
    sim.write(f"{a}\t{sp}\t{f['call']}\t{f['best']}\t{f['best_dis']}\t{','.join(d)}\n")
    if f["call"] == "MISMATCH" or "MISMATCH" in d:
        bad.append((a, sp, f["call"], f["best"], d.count("MISMATCH")))
sim.close()
say("records with any MISMATCH:", len(bad))
for b in bad:
    say("  ", *b)
c3 &= not bad
say("Control 3", "PASS" if c3 else "FAIL")

say("== Control 4: label swap to the nearest other accepted species")
c4 = True
for r in RUNS:
    wrong = full[r]["next_sp"]
    o = call.classify(cnt[r], wrong, n_min)
    d = [call.classify(subsample(cnt[r], n_min), wrong, 0)["call"] for _ in range(20)]
    c4 &= o["call"] == "MISMATCH"
    say(
        r,
        "as",
        wrong,
        "->",
        o["call"],
        "f",
        o.get("f_label"),
        "n",
        o.get("n_label"),
        "| at N_min MISMATCH",
        d.count("MISMATCH"),
        "/20",
    )
say("Control 4", "PASS" if c4 else "FAIL")
