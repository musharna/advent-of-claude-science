"""Does a flower part's visible reflectance (420-700 nm) predict its UV (300-380 nm), and is that lost
when the spectrum is reduced to three numbers? Rules in spectra_plan.md.
Inputs: data/savanna_curves.csv, raw/savanna/savanna.pdf (captions). Outputs: out/spectra/fit_*.csv.
Usage: python spectra_fit.py"""

import os
import re

import colour
import numpy as np
import pandas as pd
import pymupdf
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

os.makedirs("out/spectra", exist_ok=True)

rng = np.random.default_rng(20261205)
ALPHAS = np.logspace(-3, 4, 30)


def captions():
    t = re.sub(r"\s+", " ", " ".join(p.get_text() for p in pymupdf.open("raw/savanna/savanna.pdf")))
    rows = {int(n): (sp, fam) for n, sp, fam in re.findall(
        r"Row (\d+)\. (.+?) \(([A-Z][a-z]+aceae|Compositae|Leguminosae)\)", t)}
    rows[43] = ("Chromolaena laevigata", "Compositae")  # nested parentheses defeat the pattern
    cls = {**{1: "R"}, **{i: "A" for i in range(2, 44)}, **{i: "BE" for i in (44, 45)},
           **{i: "CR" for i in range(46, 56)}}
    return rows, cls


def table():
    d = pd.read_csv("data/savanna_curves.csv")
    w = d.pivot_table(index=["plot", "part"], columns="nm", values="refl", dropna=False)
    w = w.reindex(columns=range(300, 701))
    rows, cls = captions()
    plots = sorted(d["plot"].unique())
    meta = {p: (i + 1,) + rows[i + 1] + (cls[i + 1],) for i, p in enumerate(plots)}
    uvf = w.loc[:, 300:380].notna().mean(1)
    visf = w.loc[:, 420:700].notna().mean(1)
    keep = (uvf >= 0.5) & (visf >= 0.8)
    print(f"curves: {len(w)}, in the fit: {keep.sum()} (left out: {(~keep).sum()})")
    pd.Series(~keep[~keep]).reset_index().to_csv("out/spectra/fit_left_out.csv", index=False)
    w = w[keep]
    vis = w.loc[:, 420:700].interpolate(axis=1, limit_direction="both")
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    cm = np.array([cmfs[n] for n in range(420, 701)])  # 281 x 3
    xyz = vis.values @ cm / cm[:, 1].sum()
    bins = np.array([vis.loc[:, b : b + 9].mean(1) for b in range(420, 700, 10)]).T
    t = pd.DataFrame(index=w.index)
    t["row"], t["species"], t["family"], t["uvclass"] = zip(*[meta[p] for p in w.index.get_level_values(0)])
    t["uv"] = w.loc[:, 300:380].mean(1)
    t["X"], t["Y"], t["Z"] = xyz.T
    return t, bins, vis


def cv(X, y, fam):
    pred = np.empty(len(y))
    for f in np.unique(fam):
        te = fam == f
        m = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(X[~te], y[~te])
        pred[te] = m.predict(X[te])
    return pred


def r(a, b):
    return np.corrcoef(a, b)[0, 1]


def boot(preds, y, fam, n=2000):
    fams = np.unique(fam)
    idx = {f: np.where(fam == f)[0] for f in fams}
    out = []
    for _ in range(n):
        s = np.concatenate([idx[f] for f in rng.choice(fams, len(fams))])
        out.append({k: r(p[s], y[s]) for k, p in preds.items()})
    return pd.DataFrame(out)


def contrasts(t, preds):
    rows = []
    for sp, g in t.reset_index().groupby("species"):
        ix = g.index.values
        for i in range(len(ix)):
            for j in range(i + 1, len(ix)):
                rows.append({"true": t.uv.values[ix[i]] - t.uv.values[ix[j]],
                             **{k: p[ix[i]] - p[ix[j]] for k, p in preds.items()}})
    c = pd.DataFrame(rows)
    return len(c), {k: r(c[k], c["true"]) for k in preds}


def main():
    t, bins, vis = table()
    y, fam = t.uv.values, t.family.values
    print(f"{len(t)} curves, {t.species.nunique()} species, {t.family.nunique()} families; "
          f"UV mean 300-380 nm: median {np.median(y):.1f}%, range {y.min():.1f}-{y.max():.1f}")
    feats = {"a_brightness": t[["Y"]].values, "b_xyz": t[["X", "Y", "Z"]].values, "c_spectrum": bins}
    preds = {k: cv(X, y, fam) for k, X in feats.items()}
    for k, p in preds.items():
        print(f"{k:13s} r = {r(p, y):.3f}")
    # controls
    ys = rng.permutation(y)
    print(f"shuffled target, spectrum: r = {r(cv(bins, ys, fam), ys):.3f}")
    plant = vis.loc[:, 450:500].mean(1).values / vis.mean(1).values
    plant = (plant - plant.mean()) / plant.std() * y.std() + y.mean()
    pc, pa = cv(bins, plant, fam), cv(t[["Y"]].values, plant, fam)
    print(f"planted (450-500 nm shape): spectrum r = {r(pc, plant):.3f}, brightness r = {r(pa, plant):.3f}")
    b = boot(preds, y, fam)
    for a_, b_ in (("c_spectrum", "b_xyz"), ("b_xyz", "a_brightness"), ("c_spectrum", "a_brightness")):
        dlt = b[a_] - b[b_]
        print(f"{a_} - {b_}: {r(preds[a_], y) - r(preds[b_], y):+.3f} "
              f"(95% family bootstrap {np.percentile(dlt, 2.5):+.3f} to {np.percentile(dlt, 97.5):+.3f})")
    n, cr = contrasts(t, preds)
    print(f"part-to-part differences within species ({n} pairs): " + ", ".join(f"{k} r = {v:.3f}" for k, v in cr.items()))
    out = t.copy()
    for k, p in preds.items():
        out[k] = p
    out.to_csv("out/spectra/fit_predictions.csv")


if __name__ == "__main__":
    main()
