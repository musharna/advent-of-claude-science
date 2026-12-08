"""Planted known answers (PREREG 'Harness checks'). Must print ALL PASS before any real score is read."""
import sys, signal; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
import numpy as np; from sklearn.metrics import roc_auc_score
sys.path.insert(0, sys.path[0]); from lib import auc, direction, null_dirs, pct, observer_split
y = np.r_[np.ones(50), np.zeros(50)]
assert auc(np.r_[np.arange(50) + 100, np.arange(50)], y) == 1.0
assert auc(np.r_[np.arange(50), np.arange(50) + 100], y) == 0.0
assert auc(np.zeros(100), y) == 0.5
rng = np.random.default_rng(0)
for _ in range(20):
    s = rng.integers(0, 20, 300).astype(float); yy = rng.random(300) < 0.3
    assert abs(auc(s, yy) - roc_auc_score(yy, s)) < 1e-9
# direction pipeline with planted axis
D = 768; ax = np.zeros(D); ax[5] = 1
def synth(shift, n=400):
    E = rng.standard_normal((n, D)) * 0.03; yy = (np.arange(n) % 4 == 0).astype(int); E[yy == 1] += shift * ax
    E /= np.linalg.norm(E, axis=1, keepdims=True); users = rng.integers(0, 150, n); return E, yy, users
E, yy, us = synth(0.3); A = observer_split(us); w = direction(E[A], yy[A])
cos = float(w @ ax); h = auc(E[~A] @ w, yy[~A]); assert cos > 0.9 and h > 0.99, (cos, h)
E0, y0, u0 = synth(0.0); A0 = observer_split(u0); h0 = auc(E0[~A0] @ direction(E0[A0], y0[A0]), y0[~A0]); assert abs(h0 - 0.5) < 0.1, h0
nl = rng.random(200); assert pct(nl.max(), nl) == 99.5 and pct(nl.max() + 1, nl) == 100 and pct(nl.min() - 1, nl) == 0
N = null_dirs(D); assert N.shape == (200, D) and np.allclose(np.linalg.norm(N, axis=1), 1)
print(f"ALL PASS (planted cos {cos:.3f}, held-out AUC {h:.3f}; no-shift AUC {h0:.3f})")
