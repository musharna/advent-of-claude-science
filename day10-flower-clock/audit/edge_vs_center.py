"""Is the early edge informative beyond the center (mean d)? And does opening predict E once closing is held fixed?"""
import json, os, sys, signal
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
import numpy as np
sp = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../results_c.json")))["species"]
sp = [s for s in sp if s["open"] is not None]
rk = lambda x: np.argsort(np.argsort(x)).astype(float)
sr = lambda a, b: float(np.corrcoef(rk(a), rk(b))[0, 1])
t = np.array([s["open"] for s in sp]); E = np.array([s["E"][0] for s in sp]); M = np.array([s["mean"][0] for s in sp])
print("n", len(sp), "rho(open,E)", round(sr(t, E), 3), "rho(open,mean)", round(sr(t, M), 3), "rho(open,E-mean)", round(sr(t, E - M), 3), "rho(E,mean)", round(sr(E, M), 3))
def partial(x, y, z):  # rank partial correlation of x,y given z
    X, Y, Z = rk(x), rk(y), np.column_stack([np.ones(len(z)), rk(z)])
    rx = X - Z @ np.linalg.lstsq(Z, X, rcond=None)[0]; ry = Y - Z @ np.linalg.lstsq(Z, Y, rcond=None)[0]
    return float(np.corrcoef(rx, ry)[0, 1])
c = [s for s in sp if s["close"] is not None]
to, tc, Ec = (np.array([s[k] for s in c]) for k in ("open", "close")), None, None
to = np.array([s["open"] for s in c]); tc = np.array([s["close"] for s in c]); Ec = np.array([s["E"][0] for s in c])
print("two-time species", len(c), "rho(open,close)", round(sr(to, tc), 3), "rho(open,E)", round(sr(to, Ec), 3), "rho(close,E)", round(sr(tc, Ec), 3),
      "partial(open,E|close)", round(partial(to, Ec, tc), 3), "partial(close,E|open)", round(partial(tc, Ec, to), 3))
