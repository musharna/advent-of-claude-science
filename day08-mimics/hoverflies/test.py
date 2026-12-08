# Hoverfly test: per model, "wasp" call rate per species; gate (real wasps vs non-mimetic flies),
# Spearman of human fidelity vs call rate across wasp-mimic species with a species-bootstrap 95% CI, pooled ratio.
# Input: photos.csv, penney_fidelity.csv, sam.csv, other_scores.csv, emb_<model>.npz. Output: results/test.txt,
# results/species_rates.csv. Usage: python test.py   |   python test.py selftest  (null and planted fake data)
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

N_BOOT, MIN_N = 2000, 15


def ratio_ci(d, a, b, rng):
    """Hit-rate ratio group a / group b, 95% CI from resampling taxa within each group."""
    ga = {t: x.c.values for t, x in d[d.group == a].groupby("taxon")}
    gb = {t: x.c.values for t, x in d[d.group == b].groupby("taxon")}
    boot = []
    for _ in range(N_BOOT):
        ra = np.concatenate([ga[t] for t in rng.choice(list(ga), len(ga))]).mean()
        rb = np.concatenate([gb[t] for t in rng.choice(list(gb), len(gb))]).mean()
        boot.append(ra / rb if rb > 0 else np.inf)
    pa, pb = d[d.group == a].c.mean(), d[d.group == b].c.mean()
    # "lower"/"higher" pick actual draws: interpolating between infinite ratios (zero hits in b) gives nan
    lo = np.percentile(boot, 2.5, method="lower")
    hi = np.percentile(boot, 97.5, method="higher")
    return pa, pb, (pa / pb if pb else np.inf), lo, hi


def test_one(d, fid, rng):
    """d: one row per photo with group, taxon, c (bool call). fid: species -> bar_px."""
    sp = d[d.group == "wasp_mimic"].groupby("taxon").c.mean().rename("rate").to_frame()
    sp["fid"] = sp.index.map(fid)
    rho = spearmanr(sp.fid, sp.rate).statistic
    boot = []
    for _ in range(N_BOOT):
        s = sp.iloc[rng.integers(0, len(sp), len(sp))]
        if s.rate.nunique() > 1 and s.fid.nunique() > 1:
            boot.append(spearmanr(s.fid, s.rate).statistic)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return (
        rho,
        lo,
        hi,
        len(sp),
        ratio_ci(d, "wasp", "fly", rng),
        ratio_ci(d, "wasp_mimic", "fly", rng),
    )


def fmt(name, r):
    rho, lo, hi, n, g, p = r
    gate = g[3] > 2
    claim = gate and lo > 0
    return (
        f"{name}: rho {rho:+.2f} [{lo:+.2f}, {hi:+.2f}] over {n} wasp-mimic species  "
        f"{'PASS' if claim else ('no claim' if gate else 'UNINFORMATIVE (gate failed)')}\n"
        f"  gate wasp {g[0]:.3f} vs fly {g[1]:.3f}, ratio {g[2]:.2f} [{g[3]:.2f}, {g[4]:.2f}]\n"
        f"  pooled wasp mimics {p[0]:.3f} vs fly {p[1]:.3f}, ratio {p[2]:.2f} [{p[3]:.2f}, {p[4]:.2f}]"
    )


def selftest():
    rng = np.random.default_rng(1)
    fid = pd.read_csv("penney_fidelity.csv")
    fid = dict(zip(fid.species, fid.bar_px))
    sp = [s for s in fid][:26]
    rows = []
    for planted in (False, True):
        d = []
        for s in sp:
            p = 0.05 + 0.6 * fid[s] / 175 if planted else 0.3
            d += [("wasp_mimic", s, rng.random() < p) for _ in range(40)]
        for g, p in (("wasp", 0.8), ("fly", 0.05)):
            for t in range(4):
                d += [(g, f"{g}{t}", rng.random() < p) for _ in range(40)]
        d = pd.DataFrame(d, columns=["group", "taxon", "c"])
        rows.append(fmt("planted" if planted else "null", test_one(d, fid, rng)))
    print("\n".join(rows))


if len(sys.argv) > 1 and sys.argv[1] == "selftest":
    selftest()
    sys.exit()
rng = np.random.default_rng(0)
P = pd.read_csv("photos.csv")
F = pd.read_csv("penney_fidelity.csv")
fid = dict(zip(F.species, F.bar_px))
keep = P.groupby("taxon").file.transform("size") >= MIN_N
P = P[keep].reset_index(drop=True)
S = pd.read_csv("sam.csv").set_index("file").reindex(P.file)
O = pd.read_csv("other_scores.csv").set_index("file").reindex(P.file)
calls = {"sam3": S.n_wasp.values > 0}
notes = []
for m in ("owl", "gdino"):
    thr = np.percentile(O[m].values[P.group.values == "wasp"], 10)
    calls[m] = O[m].values >= thr
    notes.append(f"{m} threshold {thr:.4f} (finds a wasp in 90% of real wasp photos)")
calls["qwen"] = O.qwen.astype(str).str.startswith("yes").values
A = pd.read_csv("photos.csv").file
for m in ("bioclip2", "clip_l14"):
    E = np.load(f"emb_{m}.npz")
    calls[m] = (
        pd.Series((E["img"] @ E["txt"].T).argmax(1) == 1, index=A)
        .reindex(P.file)
        .values
    )  # 1 = wasp
out = [
    f"species with >= {MIN_N} photos: "
    + ", ".join(f"{g} {n}" for g, n in P.groupby("group").taxon.nunique().items())
]
out += notes
tab = P[["group", "taxon"]].drop_duplicates().set_index("taxon")
for m, c in calls.items():
    d = P.assign(c=np.asarray(c, bool))
    out.append(fmt(m, test_one(d, fid, rng)))
    tab[m] = d.groupby("taxon").c.mean()
d = P.assign(c=S.n_bee.values > 0)
bm = d[d.group.isin(["bee_mimic", "bee", "fly"])].groupby(["group", "taxon"]).c.mean()
out.append("SAM 3 'bee' rate (shown, no claim):\n" + bm.round(2).to_string())
tab["fidelity_px"] = tab.index.map(fid)
tab["n"] = P.groupby("taxon").size()
os.makedirs("results", exist_ok=True)
tab.sort_values(["group", "fidelity_px"]).round(3).to_csv("results/species_rates.csv")
open("results/test.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
