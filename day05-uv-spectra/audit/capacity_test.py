"""Audit day05: is the camera-vs-spectrum gap a linear-model artifact? Same splits as the study; XYZ and spectrum
each also get a nonlinear learner (cubic ridge, gradient boosting). Positive control: published ridge r values.
Run from sandbox/ with src/ on PYTHONPATH."""

import contextlib
import io
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(560)
import band_fit


import numpy as np
from band_fit import feats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from spectra_fit import ALPHAS, r

PICK = {
    "savanna": (480, 10),
    "FReD": (490, 10),
    "Ishii": (420, 10),
    "Dorin+Shrestha": (480, 10),
    "Dryad": (480, 10),
}


def xyz_plus(
    v,
):  # XYZ plus chromaticity x, y (still only what a 3-channel camera records)
    X = feats(v)
    s = X.sum(1, keepdims=True) + 1e-9
    return np.column_stack([X, X[:, :2] / s])


MODELS = {
    "xyz_ridge": (
        lambda v, c: feats(v),
        lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)),
    ),
    "xyz_cubic": (
        lambda v, c: feats(v),
        lambda: make_pipeline(
            StandardScaler(),
            PolynomialFeatures(3),
            StandardScaler(),
            RidgeCV(alphas=ALPHAS),
        ),
    ),
    "xyz_hgb": (
        lambda v, c: xyz_plus(v),
        lambda: HistGradientBoostingRegressor(random_state=0),
    ),
    "band_ridge": (
        lambda v, c: feats(v, c),
        lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)),
    ),
    "band_hgb": (
        lambda v, c: np.column_stack([xyz_plus(v), feats(v, c)[:, 3]]),
        lambda: HistGradientBoostingRegressor(random_state=0),
    ),
    "spec_ridge": (
        lambda v, c: feats(v, "spectrum"),
        lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)),
    ),
    "spec_hgb": (
        lambda v, c: feats(v, "spectrum"),
        lambda: HistGradientBoostingRegressor(random_state=0),
    ),
}


A = np.load("/home/mjarnold/advent-work/audit-2026-12-16/day05-uv-spectra/arrays.npz")
SETS = ["savanna", "FReD", "Ishii", "Dorin+Shrestha"]
part = sys.argv[1]
if part == "across":
    print("held-out r; columns: " + " ".join(MODELS), flush=True)
    for h in SETS + ["Dryad"]:
        tr = [s for s in SETS if s != h]
        V, Y = (np.concatenate([A[f"{s}_{x}"] for s in tr]) for x in "vy")
        v, y = A[f"{h}_v"], A[f"{h}_y"]
        row = {k: r(m().fit(f(V, PICK[h]), Y).predict(f(v, PICK[h])), y) for k, (f, m) in MODELS.items()}
        print(f"{h:15s} " + " ".join(f"{row[k]:.3f}" for k in MODELS), flush=True)
else:  # within one set, families held out: leave-one-family-out for ridge (published scheme), 10 group folds for all
    v, y, fam = A[f"{part}_v"], A[f"{part}_y"], A[f"{part}_f"]
    f, m = MODELS["xyz_ridge"]; fs, ms = MODELS["spec_ridge"]
    for name, (ff, mm) in (("xyz_ridge", (f, m)), ("spec_ridge", (fs, ms))):
        X, pred = ff(v, None), np.empty(len(y))
        for g in np.unique(fam):
            te = fam == g
            pred[te] = mm().fit(X[~te], y[~te]).predict(X[te])
        print(f"{part} leave-one-family-out {name}: r = {r(pred, y):.3f}", flush=True)
    for k in ("xyz_ridge", "xyz_cubic", "xyz_hgb", "spec_ridge", "spec_hgb"):
        ff, mm = MODELS[k]
        X, pred = ff(v, None), np.empty(len(y))
        for tr, te in GroupKFold(10).split(X, y, fam):
            pred[te] = mm().fit(X[tr], y[tr]).predict(X[te])
        print(f"{part} 10 family folds {k:10s}: r = {r(pred, y):.3f}", flush=True)
