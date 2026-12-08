# Mimic panel test: per mimic and model, call rates for mimic, relative and target photos; gate = target
# vs relative ratio, claim = mimic vs relative ratio, 95% CIs from resampling taxa then photos within taxa.
# Input: photos.csv, sam.csv, other_scores.csv, emb_<model>.npz. Output: results/test.txt, results/rates.csv.
# Usage: python test.py   |   python test.py selftest  (null and planted fake data)
import os
import sys

import numpy as np
import pandas as pd

from panel import PANEL

N_BOOT, MIN_TAXON, MIN_MIMIC = 2000, 15, 30


def boot_rate(g, rng):
    """g: dict taxon -> bool array. One draw: resample taxa, then photos within each drawn taxon."""
    ts = rng.choice(list(g), len(g))
    return np.concatenate([rng.choice(g[t], len(g[t])) for t in ts]).mean()


def div(x, y):
    """Rate ratio; no calls in the first group is 0 (no evidence), even when the second also has none."""
    return 0.0 if x == 0 else (x / y if y > 0 else np.inf)


def ratio(d, a, b, rng):
    ga = {t: x.c.values for t, x in d[d.role == a].groupby("taxon")}
    gb = {t: x.c.values for t, x in d[d.role == b].groupby("taxon")}
    boot = []
    for _ in range(N_BOOT):
        ra, rb = boot_rate(ga, rng), boot_rate(gb, rng)
        boot.append(div(ra, rb))
    pa, pb = d[d.role == a].c.mean(), d[d.role == b].c.mean()
    # "lower"/"higher" pick actual draws: interpolating between infinite ratios gives nan
    lo, hi = (
        np.percentile(boot, 2.5, method="lower"),
        np.percentile(boot, 97.5, method="higher"),
    )
    return pa, pb, div(pa, pb), lo, hi


def verdict(d, rng):
    g, c = ratio(d, "target", "relative", rng), ratio(d, "mimic", "relative", rng)
    v = (
        "PASS"
        if g[3] > 2 and c[3] > 2
        else ("no claim" if g[3] > 2 else "can't tell (gate)")
    )
    return g, c, v


def selftest():
    rng = np.random.default_rng(1)
    for name, pm in (("null", 0.05), ("planted", 0.4), ("zero", 0.0)):
        d = [
            ("target", f"t{k}", rng.random() < 0.9) for k in range(4) for _ in range(40)
        ]
        d += [
            ("relative", f"r{k}", pm > 0 and rng.random() < 0.05)
            for k in range(4)
            for _ in range(40)
        ]
        d += [("mimic", "m0", rng.random() < pm) for _ in range(60)]
        g, c, v = verdict(pd.DataFrame(d, columns=["role", "taxon", "c"]), rng)
        print(
            f"{name}: mimic {c[0]:.2f} vs relative {c[1]:.2f}, ratio {c[2]:.1f} [{c[3]:.1f}, {c[4]:.1f}]  {v}"
        )


if len(sys.argv) > 1 and sys.argv[1] == "selftest":
    selftest()
    sys.exit()
rng = np.random.default_rng(0)
P = pd.read_csv("photos.csv")
P = P[P.groupby(["mimic", "taxon"]).file.transform("size") >= MIN_TAXON]
P = P[
    P.groupby("mimic").role.transform(lambda r: (r == "mimic").sum()) >= MIN_MIMIC
].reset_index(drop=True)
S = pd.read_csv("sam.csv").set_index("file").reindex(P.file)
O = pd.read_csv("other_scores.csv").set_index("file").reindex(P.file)
calls = {
    "sam3": S.n_sam.values > 0,
    "qwen": O.qwen.astype(str).str.startswith("yes").values,
}
for m in ("owl", "gdino"):
    c = np.zeros(len(P), bool)
    for k in P.mimic.unique():
        i = (P.mimic == k).values
        thr = np.percentile(O[m].values[i & (P.role == "target").values], 10)
        c[i] = O[m].values[i] >= thr
    calls[m] = c
A = pd.read_csv("photos.csv").file
keys = list(PANEL)
for m in ("bioclip2", "clip_l14"):
    E = np.load(f"emb_{m}.npz")
    sim = pd.DataFrame(E["img"] @ E["txt"].T, index=A).reindex(P.file).values
    k = P.mimic.map(keys.index).values
    calls[m] = (
        sim[np.arange(len(P)), 2 * k] > sim[np.arange(len(P)), 2 * k + 1]
    )  # target word beats the truth
os.makedirs("results", exist_ok=True)
pd.DataFrame(calls).assign(file=P.file.values, mimic=P.mimic.values, role=P.role.values).to_csv(
    "results/calls.csv", index=False
)
out, tab = [], []
for k in keys:
    d0 = P[P.mimic == k]
    if d0.empty:
        out.append(f"== {k}: dropped (too few photos)")
        continue
    n = d0.groupby("role").size().to_dict()
    out.append(f"== {k} ({PANEL[k]['word']}): photos {n}")
    for m, c in calls.items():
        d = d0.assign(c=np.asarray(c, bool)[d0.index])
        g, cl, v = verdict(d, rng)
        out.append(
            f"  {m:9s} target {g[0]:.2f}  relative {g[1]:.2f}  mimic {cl[0]:.2f}  "
            f"mimic/relative {cl[2]:.1f} [{cl[3]:.1f}, {cl[4]:.1f}]  {v}"
        )
        tab.append(
            dict(
                mimic=k,
                model=m,
                target=g[0],
                relative=g[1],
                mimic_rate=cl[0],
                ratio=cl[2],
                lo=cl[3],
                hi=cl[4],
                gate_lo=g[3],
                verdict=v,
            )
        )
os.makedirs("results", exist_ok=True)
pd.DataFrame(tab).round(3).to_csv("results/rates.csv", index=False)
open("results/test.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
