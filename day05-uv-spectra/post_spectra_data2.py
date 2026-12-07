"""Data for redesigned post figures. (1) FReD flower pairs a camera sees as the same color but that differ in UV,
picked by a fixed rule, with human-view sRGB and bee-view false color. (2) Held-out gain from one extra 10 nm band
at each visible wavelength, per left-out dataset. Outputs: out/post_spectra/{mosaic,gain,rainbow}.csv"""
import contextlib
import io

import colour
import numpy as np
import pandas as pd

import fred_fit
from band_fit import band, feats, load, model
from spectra_fit import r

# (1) pairs
with contextlib.redirect_stdout(io.StringIO()):
    rec, w = fred_fit.load()
W = w.values
nm = np.arange(300, 701)
sd = lambda v: colour.SpectralDistribution(dict(zip(nm[80:], v[80:] / 100)))  # 380-700
ill = colour.SDS_ILLUMINANTS["D65"]
cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
XYZ = np.array([colour.sd_to_XYZ(sd(v), cmfs, ill) for v in W]) / 100
lab = colour.XYZ_to_Lab(XYZ)
rgb = np.clip(colour.XYZ_to_sRGB(XYZ), 0, 1)
uv = W[:, :81].mean(1)
bee = np.column_stack([W[:, 200:301].mean(1), W[:, 100:201].mean(1), W[:, 0:101].mean(1)]) / 100  # R=green, G=blue, B=UV
bee = np.clip(bee / np.percentile(bee, 99), 0, 1)
ok = rec.section.str.contains("whole|flower", case=False).values & (lab[:, 0] > 30)
i = np.where(ok)[0]
dE = np.linalg.norm(lab[i][:, None] - lab[i][None], axis=2)
dU = np.abs(uv[i][:, None] - uv[i][None])
dE[(dU < 15) | (np.arange(len(i))[:, None] >= np.arange(len(i))[None])] = np.inf
pairs, used = [], set()
for a, b in zip(*np.unravel_index(np.argsort(dE, axis=None), dE.shape)):
    if not np.isfinite(dE[a, b]) or len(pairs) == 12:
        break
    ga, gb = rec.genus.iloc[i[a]], rec.genus.iloc[i[b]]
    if {i[a], i[b]} & used or {ga, gb} & {g for p in pairs for g in p[3]}:
        continue
    used |= {i[a], i[b]}
    pairs.append((i[a], i[b], dE[a, b], {ga, gb}))
rows = []
for k, (a, b, d, _) in enumerate(pairs):
    for side, j in (("left", a), ("right", b)):
        rows.append(dict(pair=k + 1, side=side, name=f"{rec.genus.iloc[j]} {rec.species.iloc[j]}".strip(),
                         dE=round(d, 2), uv=round(uv[j], 1),
                         human="#%02x%02x%02x" % tuple((rgb[j] * 255).round().astype(int)),
                         bee="#%02x%02x%02x" % tuple((bee[j] * 255).round().astype(int))))
m = pd.DataFrame(rows)
m.to_csv("out/post_spectra/mosaic.csv", index=False)
print(m.to_string())

# (2) gain curve
sets = load()
g = []
for held in sets:
    tr = [sets[k] for k in sets if k != held]
    V, Y = (np.concatenate([t[i] for t in tr]) for i in range(2))
    v, y, _ = sets[held]
    base = r(model().fit(feats(V), Y).predict(feats(v)), y)
    for c in range(420, 701, 5):
        g.append(dict(held=held, nm=c, gain=r(model().fit(feats(V, (c, 10)), Y).predict(feats(v, (c, 10))), y) - base))
G = pd.DataFrame(g)
G.to_csv("out/post_spectra/gain.csv", index=False)
print(G.groupby("nm").gain.mean().sort_values(ascending=False).head(6).round(3))
# rainbow strip colors (monochromatic light, scaled)
lam = np.arange(400, 701)
xyz = np.array([cmfs[l] for l in lam])
c = np.clip(colour.XYZ_to_sRGB(xyz / xyz[:, 1].max() * 0.9), 0, None)
c = c / c.max(1, keepdims=True)
pd.DataFrame(dict(nm=lam, col=["#%02x%02x%02x" % tuple((x * 255).round().astype(int)) for x in c])).to_csv(
    "out/post_spectra/rainbow.csv", index=False)
