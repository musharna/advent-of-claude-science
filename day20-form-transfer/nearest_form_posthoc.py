"""Post hoc (not in PREREG_transfer.md): nearest-form recall per form for OrchidCLIP, BioCLIP 2 and the HSV
histogram, with a null from 100 permutations of the C. purpurata labels (same recipe as score_transfer.py).
Usage: python -s transfer/nearest_form_posthoc.py TEST_EMB.npz TEST_MANIFEST.csv OUT.json"""

import collections
import csv  # noqa: F401
import json
import signal
import sys

import numpy as np

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
out_path = sys.argv[3]
sys.argv = sys.argv[:3] + ["x.json", "real"]
src = open("transfer/score_transfer.py").read()
exec(src[src.index("MAP = {") : src.index("units = sorted(")])
TESTED = [
    "coerulea",
    "semialba",
    "alba",
    "rubra",
    "vinicolor",
    "suave",
    "flammea",
    "striata",
]


def recall(Dd, f):
    X = XT[f]
    cen = {s: X[(sp == s) & neg_all].mean(0) for s in np.unique(sp)}
    W = np.stack([Dd[fm] for fm in TESTED])
    C = np.stack([X[i] - cen[sp[i]] for i in range(len(sp))])
    pick = np.array(TESTED)[np.argmax(C @ W.T, 1)]
    return {fm: float(np.mean(pick[form == fm] == fm)) for fm in TESTED}


R = {}
rng = np.random.default_rng(3)
for f in ("orchidclip", "bioclip2", "hist_global"):
    obs = recall(D[f][0], f)
    null = collections.defaultdict(list)
    for _ in range(100):
        y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
        for fm, v in recall(directions(f, y)[0], f).items():
            null[fm].append(v)
    R[f] = {
        fm: {
            "recall": obs[fm],
            "null_q95": float(np.percentile(null[fm], 95)),
            "n": int((form == fm).sum()),
        }
        for fm in TESTED
    }
    R[f]["_balanced"] = float(np.mean([obs[fm] for fm in TESTED]))
    print(
        f,
        round(R[f]["_balanced"], 3),
        {
            fm: (round(v["recall"], 2), round(v["null_q95"], 2))
            for fm, v in R[f].items()
            if fm[0] != "_"
        },
        flush=True,
    )
json.dump(R, open(out_path, "w"), indent=1)
