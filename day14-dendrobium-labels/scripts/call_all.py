# Calls every full-run sample under PREREG.md + Amendment 1, then the main readout.
# In: data/full_runs.tsv, counts/<run>.counts.tsv. Out: results/calls.tsv, results/summary.txt.
# Run: python -I scripts/call_all.py
import collections
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
N_MIN = 500
COLS = [
    "run",
    "biosample",
    "bioproject",
    "strategy",
    "label_raw",
    "label",
    "call",
    "best",
    "best_dis",
    "n_cov",
    "label_dis",
    "f_label",
    "n_label",
    "next_sp",
    "next_dis",
    "f_next",
    "n_next",
    "best_acc",
]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


rows = [
    dict(
        zip(
            ["run", "sci", "strategy", "bioproject", "biosample", "spots"],
            l.split("\t"),
        )
    )
    for l in open(f"{D}/data/full_runs.tsv").read().splitlines()[1:]
]
out = []
for r in rows:
    p = f"{D}/counts/{r['run']}.counts.tsv"
    lab = call.label_name(r["sci"])
    if not os.path.exists(p):
        o = dict(call="NOT_MAPPED")
    else:
        o = call.classify(call.read_counts(p), lab, N_MIN)
    o.update(
        run=r["run"],
        biosample=r["biosample"],
        bioproject=r["bioproject"],
        strategy=r["strategy"],
        label_raw=r["sci"],
        label=lab,
    )
    out.append(o)
with open(f"{D}/results/calls.tsv", "w") as f:
    f.write("\t".join(COLS) + "\n")
    for o in out:
        f.write(
            "\t".join(
                ""
                if o.get(c) is None
                else str(round(o[c], 4) if isinstance(o.get(c), float) else o[c])
                for c in COLS
            )
            + "\n"
        )

s = open(f"{D}/results/summary.txt", "w")


def say(*a):
    print(*a)
    print(*a, file=s)


cnt = collections.Counter(o["call"] for o in out)
say("Calls:", dict(cnt.most_common()))
ok = [o for o in out if o["call"] in ("MATCH", "MISMATCH", "UNCERTAIN")]
k = sum(o["call"] == "MISMATCH" for o in ok)
lo, hi = wilson(k, len(ok))
say(
    f"Mislabel rate: {k}/{len(ok)} = {100 * k / len(ok):.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"
)
proj = {o["bioproject"] for o in ok}
bad = collections.Counter(o["bioproject"] for o in ok if o["call"] == "MISMATCH")
say(f"BioProjects with >= 1 MISMATCH: {len(bad)}/{len(proj)}", dict(bad.most_common()))
off = [o for o in ok if o["label"] == "Dendrobium officinale"]
ko = sum(o["call"] == "MISMATCH" for o in off)
lo, hi = wilson(ko, len(off))
say(
    f"officinale-labeled: {ko}/{len(off)} = {100 * ko / max(1, len(off)):.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"
)
say("By library type (MATCH/MISMATCH/UNCERTAIN):")
for t in sorted({o["strategy"] for o in ok}):
    c = collections.Counter(o["call"] for o in ok if o["strategy"] == t)
    say(f"  {t}: {c['MATCH']}/{c['MISMATCH']}/{c['UNCERTAIN']}")
say("MISMATCH and LINKED samples:")
for o in out:
    if o["call"] in ("MISMATCH", "LINKED"):
        say(
            " ",
            o["call"],
            o["run"],
            o["bioproject"],
            o["strategy"],
            o["label"],
            "->",
            o["best"],
            f"f {o['f_label']:.3f} n {o['n_label']} dis {o['best_dis']}",
        )
say(
    "Plastid mothers of UNLABELED samples:",
    dict(
        collections.Counter(
            o["best"] for o in out if o["call"] == "UNLABELED"
        ).most_common()
    ),
)
say(
    "Mixtures reported only (f_next >= 0.2 over >= 50 sites):",
    sum(
        1
        for o in out
        if o.get("f_next") is not None
        and o["f_next"] >= 0.2
        and o.get("n_next", 0) >= 50
        and o["call"] not in ("NOT_CALLABLE", "NOT_MAPPED")
    ),
)
