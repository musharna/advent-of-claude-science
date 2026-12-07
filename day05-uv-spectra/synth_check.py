"""Digitizing accuracy on synthetic plots with known curves (rules in spectra_plan.md).
Inputs: data/synth_truth.csv, out/spectra/synth_dig/curves.csv. Usage: python synth_check.py"""
import numpy as np
import pandas as pd

t = pd.read_csv("data/synth_truth.csv")
d = pd.read_csv("out/spectra/synth_dig/curves.csv")
t["key"] = t["part"].str.replace(r"\s", "", regex=True).str.lower()
d["key"] = d["part"].str.replace(r"\s", "", regex=True).str.lower().str.replace("l", "l")
d = d.rename(columns={"plot": "synth", "refl": "dig"})
m = t.merge(d[["synth", "key", "nm", "dig", "source"]], on=["synth", "key", "nm"], how="left")
found = m.groupby(["synth", "key"]).dig.apply(lambda s: s.notna().any())
print(f"curves found: {found.sum()}/{len(found)}")
m = m[m.groupby(["synth", "key"]).dig.transform(lambda s: s.notna().any())]
# a point counts as covered by another curve when another true curve is within 1.5 units
w = t.pivot_table(index=["synth", "nm"], columns="k", values="refl")
def near(r):
    others = w.loc[(r.synth, r.nm)].drop(r.k).dropna()
    return bool(len(others)) and float(np.abs(others - r.refl).min()) < 1.5
m["crowded"] = [near(r) for r in m.itertuples()]
e = (m.dig - m.refl).abs()
per = m.assign(e=e).groupby(["synth", "key"]).e.apply(lambda s: np.sqrt(np.nanmean(s**2)))
clear = e[~m.crowded]
print(f"filled: {m.dig.notna().mean():.3f} of points; UV 300-380: {m[m.nm <= 380].dig.notna().mean():.3f}")
print(f"RMSE per curve: median {per.median():.2f}  (gate <= 1.5)")
print(f"95th pct error where not crowded: {np.nanpercentile(clear, 95):.2f}  (gate <= 4)")
print(f"95th pct error where crowded: {np.nanpercentile(e[m.crowded], 95):.2f}")
uv = m[m.nm <= 380].groupby(["synth", "key"]).agg(true=("refl", "mean"), dig=("dig", "mean"), n=("dig", "count"))
uv = uv[uv.n >= 40]
print(f"UV target (mean 300-380) on {len(uv)} curves with >=50% filled: abs error median "
      f"{(uv.dig - uv.true).abs().median():.2f}, 95th {np.percentile((uv.dig - uv.true).abs(), 95):.2f}, "
      f"r = {np.corrcoef(uv.true, uv.dig)[0, 1]:.3f}")
