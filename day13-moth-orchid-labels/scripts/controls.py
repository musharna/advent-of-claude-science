# Controls 2-4 of PREREG.md: depth (sets N_min), same species other accession, mixtures.
# Inputs: controls/wgs/*.counts.tsv, controls/sim/*.counts.tsv. Output: results/controls.txt.
# Run: python -I scripts/controls.py
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
random.seed(20261211)
LEVELS = [50, 100, 150, 200, 300, 500]
WGS = {
    "SRR827612": "equestris",
    "SRR1762753": "pulcherrima",
    "SRR20710656": "B",
    "ERR7622442": "zhejiangensis",
    "SRR5483069": "A",
}
SECOND = {
    "MT800926.1": "B",
    "MW194929.1": "B",
    "MZ681481.1": "B",
    "OP723311.1": "B",
    "MZ326749.1": "zhejiangensis",
    "MZ681479.1": "difformis",
    "MZ681482.1": "mannii",
    "OP235488.1": "B",
}
out = open(f"{D}/results/controls.txt", "w")


def say(*a):
    print(*a)
    print(*a, file=out)


def subsample(cnt, n_sites, depth=3):
    # n random panel sites with >= depth reads, each cut to `depth` reads drawn without replacement
    ok = [p for p, c in cnt.items() if p in call.SITES and sum(c.values()) >= depth]
    pick = random.sample(ok, min(n_sites, len(ok)))
    sub = {}
    for p in pick:
        pool = [b for b, k in cnt[p].items() for _ in range(k)]
        draw = random.sample(pool, depth)
        sub[p] = {b: draw.count(b) for b in "ACGT"}
    return sub


# Control 1 part run here: full-depth self calls (pilot 1M-spot counts)
say("== Control 1 (full depth, pilot counts; rerun on full-run counts later)")
for r, lab in WGS.items():
    o = call.classify(
        call.discordance(call.read_counts(f"{D}/controls/wgs/{r}.counts.tsv")), lab, 0
    )
    say(
        r,
        lab,
        o["call"],
        o["best"],
        o["best_dis"],
        o["best_n"],
        "margin vs runner-up class:",
        round(
            min(
                v[0]
                for a, v in call.discordance(
                    call.read_counts(f"{D}/controls/wgs/{r}.counts.tsv")
                ).items()
                if call.ACC_CLASS[a] != lab
            )
            - o["best_dis"],
            4,
        ),
    )

say("== Control 2 (depth, 3 reads per site, 20 draws x 5 runs)")
wgs = {r: call.read_counts(f"{D}/controls/wgs/{r}.counts.tsv") for r in WGS}
n_min = None
for n in LEVELS:
    calls = []
    for r, lab in WGS.items():
        for _ in range(20):
            calls.append(
                call.classify(call.discordance(subsample(wgs[r], n)), lab, 0)["call"]
            )
    good = calls.count("MATCH")
    say(
        n,
        "MATCH",
        good,
        "/",
        len(calls),
        "MISMATCH",
        calls.count("MISMATCH"),
        "other",
        {c: calls.count(c) for c in set(calls) - {"MATCH"}},
    )
    if n_min is None and good == len(calls) and calls.count("MISMATCH") == 0:
        n_min = n
say("N_min =", n_min)
if n_min is None:
    say("CONTROL 2 FAIL: no level reached 100/100")
    sys.exit(1)

say("== Control 3 (other accession, N_min sites, 10 draws; and full depth)")
c3 = True
for a, lab in SECOND.items():
    cnt = call.read_counts(f"{D}/controls/sim/second_{a}.counts.tsv")
    full = call.classify(call.discordance(cnt), lab, n_min)
    subs = [
        call.classify(call.discordance(subsample(cnt, n_min)), lab, 0)["call"]
        for _ in range(10)
    ]
    ok = full["call"] != "MISMATCH" and "MISMATCH" not in subs  # Amendment 1
    c3 &= ok
    say(
        a,
        lab,
        "full",
        full["call"],
        full["best"],
        full["best_dis"],
        "sub MATCH",
        subs.count("MATCH"),
        "/10",
        "PASS" if ok else "FAIL",
    )
say("Control 3", "PASS" if c3 else "FAIL")

say("== Control 4 (mixtures, aphrodite + equestris)")
c4 = True
for f in ["0", "0.1", "0.3", "0.5"]:
    cnt = call.read_counts(f"{D}/controls/sim/mix_{f}.counts.tsv")
    x = y = 0
    for p, v in call.SITES.items():
        if (
            "NC_007499.1" in v
            and "NC_017609.1" in v
            and v["NC_007499.1"] != v["NC_017609.1"]
            and p in cnt
        ):
            x += cnt[p][v["NC_007499.1"]]
            y += cnt[p][v["NC_017609.1"]]
    est = 100 * y / (x + y)
    ok = abs(est - 100 * float(f)) <= 7
    c4 &= ok
    say("planted", 100 * float(f), "read", round(est, 1), "PASS" if ok else "FAIL")
say("Control 4", "PASS" if c4 else "FAIL")
