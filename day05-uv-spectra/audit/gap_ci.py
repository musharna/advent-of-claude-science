"""Audit day05: family-bootstrap interval for the 'filter closed 97% of the gap' ratio on the new Dryad sets,
plus the same contrasts with Ohashi removed. Input: the study's out/dryad/predictions.csv (read only)."""

import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(300)
import numpy as np
import pandas as pd

d = pd.read_csv(
    "/home/mjarnold/advent-of-claude-science/day05-uv-spectra/out/dryad/predictions.csv"
)
r = lambda a, b: np.corrcoef(a, b)[0, 1]


def report(d, label, n=2000, seed=20261206):
    y, fam = d.uv.values, d.family.values
    R = {k: r(d[k].values, y) for k in ("xyz", "band", "spectrum")}
    gap = (R["band"] - R["xyz"]) / (R["spectrum"] - R["xyz"])
    rng = np.random.default_rng(seed)
    fams = np.unique(fam)
    idx = {f: np.where(fam == f)[0] for f in fams}
    g, sx = [], []
    for _ in range(n):
        i = np.concatenate([idx[f] for f in rng.choice(fams, len(fams))])
        rr = {k: r(d[k].values[i], y[i]) for k in R}
        sx.append(rr["spectrum"] - rr["xyz"])
        g.append((rr["band"] - rr["xyz"]) / (rr["spectrum"] - rr["xyz"]))
    print(
        f"{label}: n {len(y)}, {len(fams)} families; r xyz {R['xyz']:.3f} band {R['band']:.3f} spectrum {R['spectrum']:.3f}; "
        f"spectrum-xyz {R['spectrum'] - R['xyz']:+.3f} (95% {np.percentile(sx, 2.5):+.3f} to {np.percentile(sx, 97.5):+.3f}); "
        f"gap closed {gap:.2f} (95% {np.percentile(g, 2.5):.2f} to {np.percentile(g, 97.5):.2f})"
    )


report(d, "pooled (published 0.514/0.633/0.637, gap 0.97)")
report(d[d.set != "Ohashi"], "without Ohashi")
report(d[d.set == "Ohashi"], "Ohashi only")
