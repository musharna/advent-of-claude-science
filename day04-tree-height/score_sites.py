"""Photo height vs LiDAR per site, with the readout-3 rules as last run (R4 inputs):
usable photo = SAM 3 'tree' mask fully in frame (measure.py flag) + finite MoGe-2 height + scene filter
(SAM 3 sky >= 1% and ground >= 1%); per tree = median over usable photos (base variant).
Pool = usable, isolated (no other inventory tree within 5 m), LiDAR > 1 m, inventory and LiDAR within 2x.
Writes results/per_tree.csv and results/sites.csv. Bootstrap/draws seed 0."""

import signal
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1800)
PH = pd.read_csv("results/photo_heights.csv")
NAME = {
    "vt": "Blacksburg VA (VT campus)",
    "wl": "Springfield OR (Willamalane)",
    "nn": "Newport News VA",
    "pdx": "Portland OR (parks)",
}


def deming(x, y):
    sxx, syy, sxy = np.var(x, ddof=1), np.var(y, ddof=1), np.cov(x, y)[0, 1]
    return (syy - sxx + np.sqrt((syy - sxx) ** 2 + 4 * sxy**2)) / (2 * sxy)


per, rows = [], []
for site in sys.argv[1:] or ["vt", "wl", "nn", "pdx"]:
    d = Path("data") / site
    if not (d / "lidar.csv").exists():
        print(site, "no lidar.csv, skipped")
        continue
    rng = np.random.default_rng(0)
    h = PH[PH.site == site].copy()
    h["oid"] = h.photo.str.split("_").str[0].astype(int)
    h["ok"] = (
        (h.usable == 1)
        & np.isfinite(h.h3d)
        & (h.h3d > 0)
        & (h.sky_frac >= 0.01)
        & (h.ground_frac >= 0.01)
    )
    ph = (
        h[h.ok]
        .groupby("oid")
        .agg(
            h_photo=("h3d", "median"),
            n_photos=("h3d", "size"),
            pix=("pix_frac", "median"),
        )
    )
    t = (
        pd.read_csv(d / "trees.csv")
        .merge(pd.read_csv(d / "lidar.csv"), on="oid")
        .merge(ph, on="oid", how="left")
    )
    t["site"] = site
    t["has_lidar"] = t.lidar_h > 1.0
    t["refs_agree"] = np.abs(np.log(t.height_m / t.lidar_h)) <= np.log(2)
    t["pool"] = t.h_photo.notna() & (t.isolated == 1) & t.has_lidar & t.refs_agree
    per.append(t)
    ref = t[(t.isolated == 1) & t.has_lidar & t.refs_agree]
    p = t[t.pool]
    xp, xl = np.log(p.h_photo.values), np.log(p.lidar_h.values)
    rho = spearmanr(xp, xl)[0]
    bs = [
        spearmanr(xp[i], xl[i])[0]
        for i in (rng.integers(0, len(p), len(p)) for _ in range(2000))
    ]
    slope = deming(xl, xp)
    bsd = [
        deming(xl[i], xp[i])
        for i in (rng.integers(0, len(p), len(p)) for _ in range(2000))
    ]
    # 20 reference trees per site: OLS log(LiDAR) ~ log(photo) on 20, predict the rest; baseline = their median
    cal, basel = [], []
    for _ in range(200):
        i = rng.permutation(len(p))
        c, o = i[:20], i[20:]
        b, a = np.polyfit(xp[c], xl[c], 1)
        cal.append(np.median(np.abs(a + b * xp[o] - xl[o])))
        basel.append(np.median(np.abs(np.median(xl[c]) - xl[o])))
    cal, basel = np.array(cal), np.array(basel)
    # pixel-size null: height = mask pixel fraction x c, c from 20 trees (same draws structure)
    rows.append(
        dict(
            site=site,
            name=NAME[site],
            trees=len(t),
            with_photo=int(t.h_photo.notna().sum()),
            pool=len(p),
            rho_ref=round(spearmanr(np.log(ref.height_m), np.log(ref.lidar_h))[0], 3),
            rho=round(rho, 3),
            rho_lo=round(np.percentile(bs, 2.5), 3),
            rho_hi=round(np.percentile(bs, 97.5), 3),
            slope=round(slope, 3),
            slope_lo=round(np.percentile(bsd, 2.5), 3),
            slope_hi=round(np.percentile(bsd, 97.5), 3),
            err_uncal=round(np.median(np.abs(xp - xl)), 3),
            bias_uncal=round(np.median(xp - xl), 3),
            err_cal20=round(np.median(cal), 3),
            err_base20=round(np.median(basel), 3),
            pct_draws_beat=round(np.mean(cal < 0.8 * basel) * 100, 1),
            lidar_max=round(p.lidar_h.max(), 1),
            lidar_min=round(p.lidar_h.min(), 1),
        )
    )
    print(rows[-1], flush=True)
Path("results").mkdir(exist_ok=True)
pd.concat(per).to_csv("results/per_tree.csv", index=False)
pd.DataFrame(rows).to_csv("results/sites.csv", index=False)
