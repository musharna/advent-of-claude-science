"""Fourth test (Dorin 2024 + Shrestha 2022) and the Ishii-vs-FReD diagnostics; rules in more_plan.md.
Inputs: raw/extra/{dorin2024,shrestha2022,ishii2025}, raw/fred. Output: stdout (tee to out/more/log.txt).
Usage: python more_fit.py"""
import contextlib
import csv
import glob
import io
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import fred_fit
from spectra_fit import ALPHAS, r
from spectra_rules import features, run

NM = range(300, 701)


def gbif_family(genera, cache="raw/extra/families_extra.csv"):
    known = dict(csv.reader(open(cache))) if os.path.exists(cache) else {}
    for g in sorted(set(genera) - set(known)):
        q = urllib.parse.urlencode({"name": g, "rank": "GENUS", "kingdom": "Plantae"})
        j = json.load(urllib.request.urlopen(f"https://api.gbif.org/v1/species/match?{q}", timeout=30))
        known[g] = j.get("family", "")
        time.sleep(1)
    csv.writer(open(cache, "w", newline="")).writerows(known.items())
    return [known[g] for g in genera]


def dorin():
    rows = []
    for d in glob.glob("raw/extra/dorin2024/*_x/Flowers*"):
        lst = glob.glob(os.path.join(d, "_FlowerData FileList*.csv"))[0]
        for line in open(lst, encoding="utf-8-sig"):
            p = [x.strip() for x in line.split(",")]
            if len(p) >= 4 and p[0].endswith(".csv") and os.path.exists(os.path.join(d, p[0])):
                s = pd.read_csv(os.path.join(d, p[0]), header=None).groupby(0)[1].mean()
                rows.append((p[2], p[3], s.reindex(NM).interpolate(limit_direction="both").values))
    return rows


def shrestha():
    rows = []
    for f in glob.glob("raw/extra/shrestha2022/data_x/*/petals/*.csv"):
        t = pd.read_csv(f).set_index("wl")
        for sp in t.columns:
            rows.append((None, sp, t[sp].reindex(NM).interpolate(limit_direction="both").values))
    fams = gbif_family([sp.split("_")[0] for _, sp, _ in rows])
    return [(fa, sp, v) for fa, (_, sp, v) in zip(fams, rows)]


def stack(rows):
    rows = [x for x in rows if x[0] and np.isfinite(x[2]).all()]
    return np.array([x[2] for x in rows]), np.array([x[0] for x in rows])


def fit_predict(Xa, ya, Xb):
    return make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(Xa, ya).predict(Xb)


def main():
    print("# A. Fourth test")
    d, s = dorin(), shrestha()
    wd, fd = stack(d)
    ws, fs = stack(s)
    print(f"Dorin rows {len(d)} -> {len(wd)}; Shrestha rows {len(s)} -> {len(ws)} (family found, finite)")
    run(np.vstack([wd, ws]), np.concatenate([fd, fs]), "Dorin + Shrestha pooled (gated)")
    run(wd, fd, "Dorin alone", shuffles=0)
    run(ws, fs, "Shrestha alone", shuffles=0)

    print("\n# B. Diagnostics")
    with contextlib.redirect_stdout(io.StringIO()):
        rec, w = fred_fit.load()
    W, F = w.values, rec.family.values
    run(W, F, "FReD all (positive control: must match fred_fit 0.163/0.239/0.538)", shuffles=0)
    for c in ("Chittka", "Menzel"):
        m = (rec.collector == c).values
        run(W[m], F[m], f"B1 FReD collector {c}", shuffles=0)
    x = pd.read_excel("raw/extra/ishii2025/DataSheet.xlsx", sheet_name="Sheett S2").set_index("WaveLength").loc[300:700]
    WI = x.T.values
    fa, ya = features(W)
    fb, yb = features(WI)
    print("B2 train FReD -> predict Ishii: " + ", ".join(f"{k} {r(fit_predict(fa[k], ya, fb[k]), yb):.3f}" for k in fa))
    print("B2 train Ishii -> predict FReD: " + ", ".join(f"{k} {r(fit_predict(fb[k], yb, fa[k]), ya):.3f}" for k in fa))
    rng = np.random.default_rng(7)
    res = []
    for _ in range(20):
        i = rng.choice(len(W), 676, replace=False)
        with contextlib.redirect_stdout(io.StringIO()):
            o = run(W[i], F[i], "sub", shuffles=0)
        res.append(o["c_spectrum"] - o["b_xyz"])
    print(f"B3 FReD subsampled to 676 (20 draws): spectrum - xyz median {np.median(res):+.3f}, "
          f"range {min(res):+.3f} to {max(res):+.3f}  (Ishii +0.034, FReD full +0.300)")


if __name__ == "__main__":
    main()
