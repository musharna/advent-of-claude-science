"""Honeybee color-hexagon distance (Chittka 1992, 10.1007/BF00199331) for the card-1 flower pairs.
Receptors: A1 template (Govardovskii et al. 2000, 10.1017/S0952523800174036) at 344/436/544 nm; D65 light; mean Shrestha 2022 leaf as
background. Input: out/post_spectra/mosaic.csv, FReD spectra. Output: out/post_spectra/hexagon.csv"""
import contextlib
import io

import colour
import numpy as np
import pandas as pd

import fred_fit

nm = np.arange(300, 701)


def a1(lmax):
    x = lmax / nm
    a = 0.8795 + 0.0459 * np.exp(-((lmax - 300) ** 2) / 11940)
    alpha = 1 / (np.exp(69.7 * (a - x)) + np.exp(28 * (0.922 - x)) + np.exp(-14.9 * (1.104 - x)) + 0.674)
    beta = 0.26 * np.exp(-(((nm - (189 + 0.315 * lmax)) / (-40.5 + 0.195 * lmax)) ** 2))
    return alpha + beta


S = np.array([a1(l) for l in (344, 436, 544)])
ill = colour.SDS_ILLUMINANTS["D65"]
I = np.array([ill[l] for l in nm])
leaf = pd.read_csv(next(iter(__import__("glob").glob("raw/extra/shrestha2022/data_x/*/lvs/*.csv")))).set_index("wl")
B = leaf.iloc[:, 0].reindex(nm).interpolate(limit_direction="both").values


def catches(R):
    return (S * R * I).sum(1) / (S * B * I).sum(1)


def hexagon(R):
    E = catches(R) / (catches(R) + 1)
    return np.array([np.sqrt(3) / 2 * (E[2] - E[0]), E[1] - 0.5 * (E[0] + E[2])])


with contextlib.redirect_stdout(io.StringIO()):
    rec, w = fred_fit.load()
W = w.values
uv = W[:, :81].mean(1)
name = (rec.genus + " " + rec.species).str.strip().values
m = pd.read_csv("out/post_spectra/mosaic.csv")
pts = []
for _, row in m.iterrows():
    k = np.where((name == row["name"]) & (np.abs(uv - row.uv) < 0.06))[0]
    if len(k) > 1:  # same name and UV: pick the record whose human-view color matches the card
        hexes = []
        for j in k:
            sd = colour.SpectralDistribution(dict(zip(nm[80:], W[j, 80:] / 100)))
            xyz = colour.sd_to_XYZ(sd, colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"], ill) / 100
            c = (np.clip(colour.XYZ_to_sRGB(xyz), 0, 1) * 255).round().astype(int)
            hexes.append("#%02x%02x%02x" % tuple(c))
        k = [j for j, h in zip(k, hexes) if h == row.human]
    assert len(k) == 1, (row["name"], len(k))
    pts.append(np.concatenate([hexagon(W[k[0]]), catches(W[k[0]])]))
P = np.array(pts)
m["hx"], m["hy"] = P[:, 0], P[:, 1]
E = P[:, [4, 3, 2]] / (P[:, [4, 3, 2]] + 1)  # receptor excitations: green->R, blue->G, UV->B
rgb = (E - E.min(0)) / (E.max(0) - E.min(0)) * 0.85 + 0.1  # per-channel stretch for display
m["bee_model"] = ["#%02x%02x%02x" % tuple(c) for c in (rgb * 255).round().astype(int)]
d = m.groupby("pair").apply(lambda g: float(np.hypot(*(g[["hx", "hy"]].values[0] - g[["hx", "hy"]].values[1]))))
m["hex_dist"] = m.pair.map(d)
m.to_csv("out/post_spectra/hexagon.csv", index=False)
print(d.round(3).to_string())
