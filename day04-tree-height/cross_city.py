"""Calibration carried between cities: least-squares fit of log LiDAR height on log photo height over
the scored trees of all other cities, applied to the held-out city. Also the same comparison against
inventory heights. Input: results/per_tree.csv. Output: results/cross_city.csv. usage: cross_city.py"""
import numpy as np
import pandas as pd

t = pd.read_csv("results/per_tree.csv")
p = t[t["pool"]]
rows = []
for site in p.site.unique():
    fit, test = p[p.site != site], p[p.site == site]
    b, a = np.polyfit(np.log(fit.h_photo), np.log(fit.lidar_h), 1)
    resid = np.log(test.lidar_h) - (a + b * np.log(test.h_photo))
    small, tall = test[test.lidar_h < 5], test[test.lidar_h > 20]
    rows.append(dict(
        site=site, n=len(test), slope_other_cities=round(b, 3),
        err_uncal=round(np.median(np.abs(np.log(test.h_photo / test.lidar_h))), 3),
        err_other_cities=round(np.median(np.abs(resid)), 3),
        ratio_under5m=round(np.median(small.h_photo / small.lidar_h), 2), n_under5m=len(small),
        ratio_over20m=round(np.median(tall.h_photo / tall.lidar_h), 2), n_over20m=len(tall),
        inv_ratio_under5m=round(np.median(small.height_m / small.lidar_h), 2),
    ))
out = pd.DataFrame(rows)
out.to_csv("results/cross_city.csv", index=False)
print(out.to_string(index=False))
