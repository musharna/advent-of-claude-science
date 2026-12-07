# Score each depth model against LiDAR on the same trees: per tree, median height over its photos.
# Input: results/compare_models.csv. Output: results/compare_scores.csv. Usage: python compare_score.py
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

d = pd.read_csv("results/compare_models.csv")
models = ["moge2", "dp2", "da3", "moge2_plane", "dp2_plane", "da3_plane"]
exif = [
    "moge2",
    "moge2_exif",
    "dp2",
    "dp2_exif",
    "da3",
    "da3_exif",
]  # Portland only (EXIF focal)
rng = np.random.default_rng(0)


def score(t, m):
    x, y = np.log(t.lidar_h.to_numpy()), np.log(t[m].to_numpy())
    ok = np.isfinite(y)
    x, y = x[ok], y[ok]
    e = y - x
    cx, cy = np.cov(x, y)[0, 1], np.var(y, ddof=1) - np.var(x, ddof=1)
    slope = (cy + np.sqrt(cy**2 + 4 * cx**2)) / (2 * cx)
    cal = []  # 20 reference trees: fit log LiDAR on log photo, error on the rest
    for _ in range(200):
        i = rng.permutation(len(x))
        a, b = i[:20], i[20:]
        k, c = np.polyfit(y[a], x[a], 1)
        cal.append(np.median(np.abs(k * y[b] + c - x[b])))
    return dict(
        n=int(ok.sum()),
        rho=spearmanr(x, y)[0],
        slope=slope,
        bias=np.exp(np.median(e)) - 1,
        err=np.exp(np.median(np.abs(e))) - 1,
        within25=np.mean(np.abs(e) < np.log(1.25)),
        err_cal20=np.exp(np.median(cal)) - 1,
    )


out = []
for site, g in d.groupby("site"):
    t = (
        g.groupby("oid")
        .agg({"lidar_h": "first", **{m: "median" for m in models + exif}})
        .reset_index()
    )
    for m in models + [m for m in exif if m.endswith("_exif")] * (site == "pdx"):
        out.append(dict(site=site, model=m, **score(t, m)))
    if site == "pdx":  # the same trees for the EXIF comparison
        te = t.dropna(subset=["moge2_exif"])
        for m in exif:
            out.append(dict(site="pdx_exif_trees", model=m, **score(te, m)))
r = pd.DataFrame(out).round(3)
r.to_csv("results/compare_scores.csv", index=False)
print(r.to_string(index=False))
