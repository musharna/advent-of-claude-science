"""Third test of 'visible spectrum predicts floral UV' on Ishii et al. 2025 (rules in ishii_plan.md).
Input: raw/extra/ishii2025/DataSheet.xlsx. Output: out/ishii/fit_log.txt via stdout. Usage: python ishii_fit.py"""
import os

import colour
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from spectra_fit import boot, cv, r

rng = np.random.default_rng(20261205)
X = "raw/extra/ishii2025/DataSheet.xlsx"
s1 = pd.read_excel(X, sheet_name="Sheet S1")
s2 = pd.read_excel(X, sheet_name="Sheett S2").set_index("WaveLength")
s2 = s2.loc[300:700]
ok = s2.notna().all() & (s2.shape[0] == 401)
s2 = s2.loc[:, ok]
fam = s1.set_index("species").reindex(s2.columns)["family"]
keep = fam.notna().values
s2, fam = s2.loc[:, keep], fam[keep].values
print(f"spectra 300-700 complete: {ok.sum()} of {len(ok)}; with family: {keep.sum()}; families {len(set(fam))}")
w = s2.T.values  # n x 401, columns 300..700
vis = w[:, 120:]
cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
cm = np.array([cmfs[n] for n in range(420, 701)])
xyz = vis @ cm / cm[:, 1].sum()
bins = np.array([vis[:, b - 420 : b - 410].mean(1) for b in range(420, 700, 10)]).T
y = w[:, :81].mean(1)
print(f"UV median {np.median(y):.1f}%, range {y.min():.1f}-{y.max():.1f}")
feats = {"a_brightness": xyz[:, [1]], "b_xyz": xyz, "c_spectrum": bins}
preds = {k: cv(Xf, y, fam) for k, Xf in feats.items()}
null = {k: [] for k in feats}
for _ in range(200):
    ys = rng.permutation(y)
    for k, Xf in feats.items():
        null[k].append(r(cv(Xf, ys, fam), ys))
for k, p in preds.items():
    n = np.array(null[k])
    print(f"{k:13s} r = {r(p, y):.3f}; null median {np.median(n):.3f}, 95th {np.percentile(n, 95):.3f}; "
          f"p = {(1 + (n >= r(p, y)).sum()) / 201:.3f}")
b = boot(preds, y, fam)
for a_, b_ in (("c_spectrum", "b_xyz"), ("b_xyz", "a_brightness")):
    d = b[a_] - b[b_]
    print(f"{a_} - {b_}: {r(preds[a_], y) - r(preds[b_], y):+.3f} (95% family bootstrap "
          f"{np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f})")
edges = list(range(420, 700, 10))
p450 = cv(bins[:, [i for i, e in enumerate(edges) if e >= 450]], y, fam)
gain, kept = r(preds["c_spectrum"], y) - r(preds["b_xyz"], y), r(p450, y) - r(preds["b_xyz"], y)
print(f"spectrum from 450 nm: r = {r(p450, y):.3f}; keeps {kept:+.3f} of the {gain:+.3f} gain")
np.save("out/ishii/preds.npy", np.column_stack([y] + [preds[k] for k in feats]))
print("Spearman: " + ", ".join(f"{k} {spearmanr(p, y)[0]:.3f}" for k, p in preds.items()))
