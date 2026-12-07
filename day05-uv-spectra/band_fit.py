"""Best single extra visible band for predicting floral UV, leave-one-dataset-out (rules in band_plan.md).
Inputs: the four spectra sets (see load()). Output: stdout, out/band/scores.csv. Usage: python band_fit.py"""
import contextlib
import io
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import fred_fit
import more_fit
import spectra_fit
from spectra_fit import ALPHAS, r
from spectra_rules import CM, EDGES

NMV = np.arange(420, 701)
CANDS = [(c, w) for c in range(420, 701, 10) for w in (10, 20, 40, 80)]
os.makedirs("out/band", exist_ok=True)


def load():
    sets = {}
    with contextlib.redirect_stdout(io.StringIO()):
        t, _, vis = spectra_fit.table()
        sets["savanna"] = (vis.values, t.uv.values, t.family.values)
        rec, w = fred_fit.load()
        sets["FReD"] = (w.values[:, 120:], w.values[:, :81].mean(1), rec.family.values)
    x = pd.read_excel("raw/extra/ishii2025/DataSheet.xlsx", sheet_name="Sheet S1")
    s2 = pd.read_excel("raw/extra/ishii2025/DataSheet.xlsx", sheet_name="Sheett S2").set_index("WaveLength").loc[300:700]
    fam = x.set_index("species")["family"].reindex(s2.columns).values
    sets["Ishii"] = (s2.T.values[:, 120:], s2.T.values[:, :81].mean(1), fam)
    wd, fd = more_fit.stack(more_fit.dorin() + more_fit.shrestha())
    sets["Dorin+Shrestha"] = (wd[:, 120:], wd[:, :81].mean(1), fd)
    return sets


def band(vis, c, w):
    g = np.exp(-0.5 * ((NMV - c) / (w / 2.355)) ** 2)
    return vis @ (g / g.sum())


def feats(vis, cand=None):
    xyz = vis @ CM / CM[:, 1].sum()
    if cand == "spectrum":
        return np.array([vis[:, b - 420 : b - 410].mean(1) for b in EDGES]).T
    return xyz if cand is None else np.column_stack([xyz, band(vis, *cand)])


def model():
    return make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS))


def inner_r(vis, y, fam, cand):
    X, pred = feats(vis, cand), np.empty(len(y))
    for tr, te in GroupKFold(10).split(X, y, fam):
        pred[te] = model().fit(X[tr], y[tr]).predict(X[te])
    return r(pred, y)


def main():
    sets = load()
    for k, (v, y, f) in sets.items():
        print(f"{k}: {len(y)} spectra, {len(set(f))} families")
    rows = []
    for held in sets:
        tr = [sets[k] for k in sets if k != held]
        V, Y, F = (np.concatenate([t[i] for t in tr]) for i in range(3))
        v, y, _ = sets[held]
        inner = {c: inner_r(V, Y, F, c) for c in CANDS}
        best = max(inner, key=inner.get)
        out = {c: r(model().fit(feats(V, c), Y).predict(feats(v, c)), y) for c in CANDS}
        base = {n: r(model().fit(feats(V, c), Y).predict(feats(v, c)), y) for n, c in (("xyz", None), ("spectrum", "spectrum"))}
        rank = 1 + sum(o > out[best] for o in out.values())
        med = float(np.median(list(out.values())))
        frac = (out[best] - base["xyz"]) / (base["spectrum"] - base["xyz"])
        rows.append(dict(held=held, center=best[0], fwhm=best[1], inner_r=inner[best], xyz=base["xyz"],
                         band=out[best], median_band=med, spectrum=base["spectrum"], rank=rank, gap_closed=frac))
        print(f"held out {held}: picked {best[0]} nm / FWHM {best[1]}; XYZ {base['xyz']:.3f}, +band {out[best]:.3f} "
              f"(rank {rank}/{len(CANDS)}, median band {med:.3f}), spectrum {base['spectrum']:.3f}; gap closed {frac:.2f}")
        for c, w in sorted(out, key=out.get, reverse=True)[:3]:
            print(f"    best on held-out itself: {c} nm / {w}: {out[(c, w)]:.3f}")
    d = pd.DataFrame(rows)
    d.to_csv("out/band/scores.csv", index=False)
    n1, n2 = (d.band > d.xyz).sum(), (d.band > d.median_band).sum()
    g = d.gap_closed.median()
    print(f"rule 1 band > XYZ: {n1}/4 {'PASS' if n1 >= 3 else 'FAIL'}; rule 2 band > median band: {n2}/4 "
          f"{'PASS' if n2 >= 3 else 'FAIL'}; rule 3 median gap closed {g:.2f} {'PASS' if g >= 0.5 else 'FAIL'}")


if __name__ == "__main__":
    main()
