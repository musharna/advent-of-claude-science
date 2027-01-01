"""How close each panel result sits to the bar: the mimic-vs-relative bootstrap of test.py with 12 random seeds.
Input: photos.csv, results/calls.csv, results/rates.csv. Output: results/seeds.csv (lowest and highest 2.5% bound,
seeds over 2, and the bound from all 24,000 draws together). Usage: python seeds.py"""
import numpy as np
import pandas as pd

exec(open("test.py").read().split("def ratio")[0])  # boot_rate, div, N_BOOT

P = pd.read_csv("photos.csv").merge(pd.read_csv("results/calls.csv"), on=["file", "mimic", "role"])
R = pd.read_csv("results/rates.csv")
R = R[(R.gate_lo > 2) & (R.mimic_rate > 0)]
low = lambda b: np.percentile(b, 2.5, method="lower")
rows = []
for r in R.itertuples():
    d = P[P.mimic == r.mimic]
    m, rel = ({t: x[r.model].values.astype(bool) for t, x in d[d.role == g].groupby("taxon")} for g in ("mimic", "relative"))
    draws = []
    for s in range(12):
        rng = np.random.default_rng(s)
        draws.append([div(boot_rate(m, rng), boot_rate(rel, rng)) for _ in range(N_BOOT)])
    lo = [low(b) for b in draws]
    rows.append([r.mimic, r.model, r.verdict, min(lo), max(lo), sum(v > 2 for v in lo), low(np.concatenate(draws))])
T = pd.DataFrame(rows, columns=["mimic", "model", "verdict", "lo_min", "lo_max", "seeds_over_2", "lo_pooled"])
T.round(3).to_csv("results/seeds.csv", index=False)
print(T.round(3).to_string(index=False))
