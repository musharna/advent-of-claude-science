# Hoverfly retest (PREREG addendum 2026-12-16 22:16): Day 8 test.py statistics with H0 published rule (argmax of bee/wasp/
# fly/flower = wasp), H1 "wasp" vs "fly" one-to-one, H2 "wasp" vs own group name (hoverfly / house fly / blow fly; wasp
# photos: mean of 1-vs-1 calls over those three). rng 0 per variant and model. Output: hover8.csv, hover8_species.csv.
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from words8 import HOVER_GROUP

H, W = (
    "/home/mjarnold/advent-of-claude-science/day08-mimics/hoverflies",
    "/home/mjarnold/advent-work/hoverflies",
)
P0 = pd.read_csv(f"{H}/photos.csv")
A = P0.file
P = P0[P0.groupby("taxon").file.transform("size") >= 15].reset_index(drop=True)
F = pd.read_csv(f"{H}/penney_fidelity.csv")
fid = dict(zip(F.species, F.bar_px))


def ratio_ci(d, a, b, rng):
    ga = {t: x.c.values for t, x in d[d.group == a].groupby("taxon")}
    gb = {t: x.c.values for t, x in d[d.group == b].groupby("taxon")}
    boot = []
    for _ in range(2000):
        ra = np.concatenate([ga[t] for t in rng.choice(list(ga), len(ga))]).mean()
        rb = np.concatenate([gb[t] for t in rng.choice(list(gb), len(gb))]).mean()
        boot.append(ra / rb if rb > 0 else np.inf)
    pa, pb = d[d.group == a].c.mean(), d[d.group == b].c.mean()
    return pa, pb, (pa / pb if pb else np.inf), np.percentile(boot, 2.5, method="lower")


rows, spr = [], []
for tag in ("clip_l14", "bioclip2"):
    z = np.load(f"txt_{tag}.npz")
    wi = {w: i for i, w in enumerate(z["words"])}
    S = (
        pd.DataFrame(np.load(f"{W}/emb_{tag}.npz")["img"], index=A)
        .reindex(P.file)
        .values
        @ z["txt"].T
    )
    col = lambda w: S[:, wi[w]]
    own = np.array([HOVER_GROUP.get(t, "hoverfly") for t in P.taxon])
    isw = (P.group == "wasp").values
    isb = P.group.isin(["bee"]).values
    h2 = np.zeros(len(P))
    nw = ~isw & ~isb
    h2[nw] = col("wasp")[nw] > S[np.where(nw)[0], [wi[n] for n in own[nw]]]
    h2[isw] = np.mean(
        [col("wasp")[isw] > col(n)[isw] for n in ("hoverfly", "house fly", "blow fly")],
        axis=0,
    )
    V = {
        "H0 published (argmax bee/wasp/fly/flower)": (
            S[:, [wi[w] for w in ("bee", "wasp", "fly", "flower")]].argmax(1) == 1
        ).astype(float),
        "H1 wasp vs fly": (col("wasp") > col("fly")).astype(float),
        "H2 wasp vs own group name": h2,
    }
    for name, c in V.items():
        rng = np.random.default_rng(0)
        d = P.assign(c=c)
        sp = (
            d[d.group == "wasp_mimic"]
            .groupby("taxon")
            .c.mean()
            .rename("rate")
            .to_frame()
        )
        sp["fid"] = sp.index.map(fid)
        rho = spearmanr(sp.fid, sp.rate).statistic
        boot = []
        for _ in range(2000):
            s = sp.iloc[rng.integers(0, len(sp), len(sp))]
            if s.rate.nunique() > 1 and s.fid.nunique() > 1:
                boot.append(spearmanr(s.fid, s.rate).statistic)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        g = ratio_ci(d, "wasp", "fly", rng)
        p = ratio_ci(d, "wasp_mimic", "fly", rng)
        gate = g[3] > 2
        verdict = (
            "PASS"
            if gate and lo > 0
            else ("no claim" if gate else "UNINFORMATIVE (gate failed)")
        )
        rows.append(
            dict(
                model=tag,
                variant=name,
                rho=rho,
                lo=lo,
                hi=hi,
                n_species=len(sp),
                wasp_rate=g[0],
                fly_rate=g[1],
                gate_lo=g[3],
                mimic_rate=p[0],
                verdict=verdict,
            )
        )
        spr += [
            dict(model=tag, variant=name, taxon=t, rate=r.rate, fidelity_px=r.fid)
            for t, r in sp.iterrows()
        ]
R = pd.DataFrame(rows)
R.round(3).to_csv("hover8.csv", index=False)
pd.DataFrame(spr).round(3).to_csv("hover8_species.csv", index=False)
pd.set_option("display.width", 250)
print(R.round(3).to_string(index=False))
