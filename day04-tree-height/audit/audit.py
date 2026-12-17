# Fair-test checks on day04 claims. Run from ./run (needs results/per_tree.csv from the positive control).
# T1 compression: OLS vs IV slope (inventory as instrument for LiDAR), ratios binned on a 2-reference height.
# T2 trivial cues for ranking: mask pixel fraction, camera-to-base distance, species median (leave-one-out).
# T3 like-for-like model comparison: dp2_plane minus moge2_plane, paired bootstrap.
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(540)
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

REPO = "/home/mjarnold/advent-of-claude-science/day04-tree-height/results/"
t = pd.read_csv("results/per_tree.csv")
p = t[t["pool"]].copy()
rng = np.random.default_rng(0)
B = 2000
ci = lambda a: f"({np.percentile(a, 2.5):.2f} to {np.percentile(a, 97.5):.2f})"

print("== T1 compression ==")
for site, g in list(p.groupby("site", sort=False)) + [("all", p)]:
    y, x, z = (
        np.log(g.h_photo.values),
        np.log(g.lidar_h.values),
        np.log(g.height_m.values),
    )
    n = len(y)

    def est(i):
        yi, xi, zi = y[i], x[i], z[i]
        ols = np.cov(xi, yi)[0, 1] / np.var(xi, ddof=1)
        iv = (
            np.cov(yi, zi)[0, 1] / np.cov(xi, zi)[0, 1]
        )  # photo vs LiDAR scale, inventory instrument
        ivinv = (
            np.cov(zi, yi)[0, 1] / np.cov(xi, yi)[0, 1]
        )  # inventory vs LiDAR scale, photo instrument
        return ols, iv, ivinv

    b = np.array([est(rng.integers(0, n, n)) for _ in range(B)])
    e = est(np.arange(n))
    print(
        f"{site:4s} n={n} OLS photo~LiDAR {e[0]:.2f} {ci(b[:, 0])} | IV(inv) {e[1]:.2f} {ci(b[:, 1])} | inv/LiDAR IV(photo) {e[2]:.2f} {ci(b[:, 2])}"
    )
# binned ratios: bin on LiDAR (as published), on inventory, and on the geometric mean of the two references
p["ref2"] = np.sqrt(p.lidar_h * p.height_m)
edges, labs = [0, 5, 20, 99], ["<5", "5-20", ">20"]
for site, g in p.groupby("site", sort=False):
    out = []
    for binv, refv in [
        ("lidar_h", "lidar_h"),
        ("height_m", "height_m"),
        ("ref2", "ref2"),
    ]:
        bb = pd.cut(g[binv], edges, labels=labs)
        r = (g.h_photo / g[refv]).groupby(bb, observed=False).agg(["median", "size"])
        out.append(
            f"bin/ref={binv}: "
            + ", ".join(
                f"{k} {v['median']:.2f} (n{int(v['size'])})" for k, v in r.iterrows()
            )
        )
    print(site, " | ".join(out))

print("\n== T2 trivial cues: Spearman rho vs LiDAR, typical error ==")
cm = pd.read_csv(REPO + "compare_models.csv")
cz = (
    cm.groupby(["site", "oid"])[["moge2_zbot", "dp2_zbot", "mask_dy", "H"]]
    .median()
    .reset_index()
)
allt = t[t.has_lidar].copy()
for site, g in p.groupby("site", sort=False):
    a = allt[allt.site == site]
    # species leave-one-out median of LiDAR height over every inventory tree with LiDAR (not just the pool)
    sp = []
    for _, r in g.iterrows():
        o = a[(a.species == r.species) & (a.oid != r.oid)].lidar_h
        sp.append(o.median() if len(o) >= 3 else np.nan)
    g = g.assign(sp=sp).merge(cz[cz.site == site], on="oid", how="left")
    x = np.log(g.lidar_h)
    res = {
        "photo (MoGe-2)": g.h_photo,
        "pix_frac only": g.pix,
        "camera-to-base dist (MoGe-2)": g.moge2_zbot,
        "species LOO median (>=3 conspecifics)": g.sp,
    }
    for k, v in res.items():
        ok = v.notna() & (v > 0)
        rho = spearmanr(np.log(v[ok]), x[ok])[0]
        rho_photo_same = spearmanr(np.log(g.h_photo[ok]), x[ok])[0]
        err = (
            np.exp(np.median(np.abs(np.log(v[ok]) - x[ok]))) - 1
            if k.startswith(("photo", "species"))
            else np.nan
        )
        print(
            f"{site:4s} {k:38s} n={ok.sum():3d} rho={rho:.2f} (photo on same trees {rho_photo_same:.2f}) err={err:.0%}"
        )
    # does the photo add rank information beyond species? partial Spearman via ranks
    ok = g.sp.notna()
    R = pd.DataFrame(
        {"l": x[ok], "ph": np.log(g.h_photo[ok]), "sp": np.log(g.sp[ok])}
    ).rank()
    c = R.corr()
    part = (c.l.ph - c.l.sp * c.ph.sp) / np.sqrt((1 - c.l.sp**2) * (1 - c.ph.sp**2))
    print(
        f"{site:4s} partial rho(photo, LiDAR | species) = {part:.2f}; rho(species, photo) = {c.ph.sp:.2f}"
    )

print(
    "\n== T3 like-for-like: dp2_plane - moge2_plane, dp2 - moge2 (paired bootstrap of trees) =="
)
rng = np.random.default_rng(1)
ms = ["moge2", "dp2", "moge2_plane", "dp2_plane"]
for site, g in cm.groupby("site"):
    tt = g.groupby("oid")[["lidar_h"] + ms].median().dropna()
    x = np.log(tt.lidar_h.to_numpy())
    Y = {m: np.log(tt[m].to_numpy()) for m in ms}
    st = lambda i, m: (
        spearmanr(x[i], Y[m][i])[0],
        np.exp(np.median(np.abs(Y[m][i] - x[i]))) - 1,
    )
    I = [rng.integers(0, len(x), len(x)) for _ in range(B)]
    for a_, b_ in [
        ("dp2_plane", "moge2_plane"),
        ("dp2", "moge2"),
        ("moge2_plane", "moge2"),
    ]:
        o = np.array([np.subtract(st(i, a_), st(i, b_)) for i in I])
        full = np.subtract(st(np.arange(len(x)), a_), st(np.arange(len(x)), b_))
        print(
            f"{site:4s} {a_:11s} - {b_:11s} n={len(x)} d_rho {full[0]:+.3f} {ci(o[:, 0])}  d_err {full[1]:+.3f} {ci(o[:, 1])}"
        )
