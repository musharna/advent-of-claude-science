"""Audit day05: swap CIE XYZ (human observer) for measured camera RGB curves (colour-science NPL set),
same 420-700 nm window, same ridge, same leave-one-set-out; does the camera baseline move?"""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
import colour, numpy as np
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
ALPHAS = np.logspace(-3, 4, 30)
r = lambda a, b: np.corrcoef(a, b)[0, 1]
CMF = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
CURVES = {"CIE_XYZ": np.array([CMF[n] for n in range(420, 701)])}
for name in colour.MSDS_CAMERA_SENSITIVITIES:
    s = colour.MSDS_CAMERA_SENSITIVITIES[name].copy().align(colour.SpectralShape(420, 700, 1), extrapolator_kwargs={"method": "Constant", "left": 0, "right": 0})
    CURVES[name] = s.values
A = np.load("arrays.npz")
SETS = ["savanna", "FReD", "Ishii", "Dorin+Shrestha"]
m = lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS))
print("held-out r (ridge, 3 channels): " + " | ".join(CURVES))
for h in SETS + ["Dryad"]:
    tr = [s for s in SETS if s != h]
    V, Y = (np.concatenate([A[f"{s}_{x}"] for s in tr]) for x in "vy")
    v, y = A[f"{h}_v"], A[f"{h}_y"]
    print(f"{h:15s} " + " | ".join(f"{r(m().fit(V @ c, Y).predict(v @ c), y):.3f}" for c in CURVES.values()))
