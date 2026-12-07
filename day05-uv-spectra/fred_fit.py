"""FReD replication of the savanna spectra test (rules in fred_plan.md), same models as spectra_fit.py.
Inputs: raw/fred/{records,families}.csv, raw/fred/csv/<id>.csv. Output: out/fred/fit_predictions.csv.
Usage: python fred_fit.py"""

import glob
import os

import colour
import numpy as np
import pandas as pd

from spectra_fit import ALPHAS, boot, cv, r  # noqa: F401  (same models and scoring)

rng = np.random.default_rng(20261205)
os.makedirs("out/fred", exist_ok=True)


def load():
    rec = pd.read_csv("raw/fred/records.csv", dtype=str).fillna("")
    fam = pd.read_csv("raw/fred/families.csv", dtype=str).fillna("")
    rec = rec.merge(fam, on="genus", how="left")
    spec = {}
    for f in glob.glob("raw/fred/csv/*.csv"):
        if os.path.getsize(f) == 0:
            continue
        d = pd.read_csv(f, header=None, names=["id", "nm", "refl"])
        s = d.groupby("nm").refl.mean()
        if s.index.min() <= 300 and s.index.max() >= 699:
            s = s.reindex(range(300, 701)).interpolate(limit_direction="both")
            spec[os.path.basename(f)[:-4]] = s.values * (100 if s.max() <= 1.5 else 1)
    rec = rec[rec.id.isin(spec)]
    left = rec[rec.family == ""]
    print(
        f"records with 300-700 nm: {len(rec)}; no family match: {len(left)} ({left.genus.nunique()} genera)"
    )
    rec = rec[rec.family != ""].reset_index(drop=True)
    w = pd.DataFrame(np.array([spec[i] for i in rec.id]), columns=range(300, 701))
    return rec, w


def main():
    rec, w = load()
    vis = w.loc[:, 420:700]
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    cm = np.array([cmfs[n] for n in range(420, 701)])
    xyz = vis.values @ cm / cm[:, 1].sum()
    bins = np.array([vis.loc[:, b : b + 9].mean(1) for b in range(420, 700, 10)]).T
    y = w.loc[:, 300:380].mean(1).values
    fam = rec.family.values
    print(
        f"{len(y)} spectra, {rec.genus.nunique()} genera, {len(set(fam))} families; "
        f"UV median {np.median(y):.1f}%, range {y.min():.1f}-{y.max():.1f}"
    )
    feats = {"a_brightness": xyz[:, [1]], "b_xyz": xyz, "c_spectrum": bins}
    preds = {k: cv(X, y, fam) for k, X in feats.items()}
    null = {k: [] for k in feats}
    for _ in range(200):
        ys = rng.permutation(y)
        for k, X in feats.items():
            null[k].append(r(cv(X, ys, fam), ys))
    for k, p in preds.items():
        n = np.array(null[k])
        print(
            f"{k:13s} r = {r(p, y):.3f}; shuffle null median {np.median(n):.3f}, 95th "
            f"{np.percentile(n, 95):.3f}; p = {(1 + (n >= r(p, y)).sum()) / 201:.3f}"
        )
    b = boot(preds, y, fam)
    for a_, b_ in (("c_spectrum", "b_xyz"), ("b_xyz", "a_brightness")):
        d = b[a_] - b[b_]
        print(
            f"{a_} - {b_}: {r(preds[a_], y) - r(preds[b_], y):+.3f} "
            f"(95% family bootstrap {np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f})"
        )
    edges = list(range(420, 700, 10))
    p450 = cv(bins[:, [i for i, e in enumerate(edges) if e >= 450]], y, fam)
    gain, kept = (
        r(preds["c_spectrum"], y) - r(preds["b_xyz"], y),
        r(p450, y) - r(preds["b_xyz"], y),
    )
    print(
        f"spectrum from 450 nm: r = {r(p450, y):.3f}; keeps {kept:+.3f} of the {gain:+.3f} gain"
    )
    from scipy.stats import spearmanr

    print(
        "Spearman: "
        + ", ".join(f"{k} {spearmanr(p, y)[0]:.3f}" for k, p in preds.items())
    )
    out = rec[["id", "genus", "species", "family", "section"]].copy()
    out["uv"] = y
    for k, p in preds.items():
        out[k] = p
    out["c_from450"] = p450
    out.to_csv("out/fred/fit_predictions.csv", index=False)


if __name__ == "__main__":
    main()
