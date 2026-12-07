# Paired bootstrap (trees resampled, 2000x) of each model's rank correlation and typical error minus MoGe-2's.
# Input: results/compare_models.csv. Output: results/compare_paired.csv. Usage: python compare_paired.py
import numpy as np, pandas as pd
from scipy.stats import spearmanr
d = pd.read_csv("results/compare_models.csv")
ms = ["moge2", "dp2", "dp2_plane", "da3_plane", "moge2_plane"]
rng, out = np.random.default_rng(1), []
for site, g in d.groupby("site"):
    t = g.groupby("oid")[["lidar_h"] + ms].median().dropna()
    x = np.log(t.lidar_h.to_numpy())
    Y = {m: np.log(t[m].to_numpy()) for m in ms}
    st = lambda i, m: (spearmanr(x[i], Y[m][i])[0], np.exp(np.median(np.abs(Y[m][i] - x[i]))) - 1)
    B = [rng.integers(0, len(x), len(x)) for _ in range(2000)]
    base = [st(i, "moge2") for i in B]
    for m in ms[1:]:
        o = np.array([st(i, m) for i in B]) - np.array(base)
        r0, e0 = st(np.arange(len(x)), m)
        out.append(dict(site=site, model=m, n=len(x), rho=r0, d_rho=o[:, 0].mean(), d_rho_lo=np.percentile(o[:, 0], 2.5),
                        d_rho_hi=np.percentile(o[:, 0], 97.5), err=e0, d_err=o[:, 1].mean(),
                        d_err_lo=np.percentile(o[:, 1], 2.5), d_err_hi=np.percentile(o[:, 1], 97.5)))
r = pd.DataFrame(out).round(3); r.to_csv("results/compare_paired.csv", index=False); print(r.to_string(index=False))
