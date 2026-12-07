"""Greedy second extra band on top of each fold's first band (rules in band2_plan.md).
Inputs: as band_fit.py, plus out/band/scores.csv. Output: stdout, out/band/scores2.csv. Usage: python band2_fit.py"""
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from band_fit import CANDS, band, feats, load, model
from spectra_fit import r


def f2(vis, b1, b2):
    return np.column_stack([feats(vis, b1), band(vis, *b2)])


def main():
    sets = load()
    one = pd.read_csv("out/band/scores.csv").set_index("held")
    rows = []
    for held in sets:
        tr = [sets[k] for k in sets if k != held]
        V, Y, F = (np.concatenate([t[i] for t in tr]) for i in range(3))
        v, y, _ = sets[held]
        b1 = (int(one.loc[held, "center"]), int(one.loc[held, "fwhm"]))
        inner = {}
        for c in CANDS:
            if c == b1:
                continue
            X, pred = f2(V, b1, c), np.empty(len(Y))
            for a, b in GroupKFold(10).split(X, Y, F):
                pred[b] = model().fit(X[a], Y[a]).predict(X[b])
            inner[c] = r(pred, Y)
        b2 = max(inner, key=inner.get)
        two = r(model().fit(f2(V, b1, b2), Y).predict(f2(v, b1, b2)), y)
        o = one.loc[held]
        gap = (two - o.xyz) / (o.spectrum - o.xyz)
        rows.append(dict(held=held, band1=f"{b1[0]}/{b1[1]}", band2=f"{b2[0]}/{b2[1]}", xyz=o.xyz, one=o.band,
                         two=two, spectrum=o.spectrum, gain=two - o.band, gap_closed2=gap))
        print(f"held out {held}: band1 {b1}, band2 {b2}; one {o.band:.3f} -> two {two:.3f} "
              f"(spectrum {o.spectrum:.3f}); gap closed {gap:.2f}")
    d = pd.DataFrame(rows)
    d.to_csv("out/band/scores2.csv", index=False)
    n, g = (d.two > d.one).sum(), d.gain.median()
    print(f"rule 1 two > one: {n}/4 {'PASS' if n >= 3 else 'FAIL'}; rule 2 median gain {g:+.3f} "
          f"{'PASS' if g >= 0.03 else 'FAIL'}")


if __name__ == "__main__":
    main()
