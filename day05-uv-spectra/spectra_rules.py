"""Shared test for 'visible spectrum predicts floral UV': rules 1-3 of fred_plan.md on any spectra matrix.
run(w, fam, label): w = n x 401 reflectance (%) at 300..700 nm, fam = family per row. Prints and returns r values."""
import colour
import numpy as np

from spectra_fit import boot, cv, r

CMFS = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
CM = np.array([CMFS[n] for n in range(420, 701)])
EDGES = list(range(420, 700, 10))


def features(w):
    vis = w[:, 120:]
    xyz = vis @ CM / CM[:, 1].sum()
    bins = np.array([vis[:, b - 420 : b - 410].mean(1) for b in EDGES]).T
    return {"a_brightness": xyz[:, [1]], "b_xyz": xyz, "c_spectrum": bins}, w[:, :81].mean(1)


def run(w, fam, label, shuffles=200, seed=20261205):
    rng = np.random.default_rng(seed)
    feats, y = features(w)
    fam = np.asarray(fam)
    print(f"== {label}: {len(y)} spectra, {len(set(fam))} families, UV median {np.median(y):.1f}%")
    preds = {k: cv(X, y, fam) for k, X in feats.items()}
    out = {k: r(p, y) for k, p in preds.items()}
    null = {k: [r(cv(X, ys, fam), ys) for ys in (rng.permutation(y) for _ in range(shuffles))] for k, X in feats.items()} if shuffles else {}
    for k in feats:
        msg = f"{k:13s} r = {out[k]:.3f}"
        if shuffles:
            n = np.array(null[k])
            msg += f"; null 95th {np.percentile(n, 95):.3f}; p = {(1 + (n >= out[k]).sum()) / (shuffles + 1):.3f}"
        print(msg)
    b = boot(preds, y, fam)
    d = b["c_spectrum"] - b["b_xyz"]
    print(f"spectrum - xyz: {out['c_spectrum'] - out['b_xyz']:+.3f} (95% family bootstrap "
          f"{np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f})")
    p450 = cv(feats["c_spectrum"][:, [i for i, e in enumerate(EDGES) if e >= 450]], y, fam)
    print(f"spectrum from 450 nm: r = {r(p450, y):.3f}")
    return out
