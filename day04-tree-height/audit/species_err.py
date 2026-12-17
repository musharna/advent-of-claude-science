# Photo typical error (raw and 20-reference calibrated, 200 draws) on the trees that have a species LOO baseline.
import signal, sys; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting\n"), sys.exit(2))); signal.alarm(300)
import numpy as np, pandas as pd
t = pd.read_csv("results/per_tree.csv"); p = t[t["pool"]]; a = t[t.has_lidar]; rng = np.random.default_rng(0)
for site, g in p.groupby("site", sort=False):
    s = a[a.site == site]
    sp = np.array([(lambda o: o.median() if len(o) >= 3 else np.nan)(s[(s.species == r.species) & (s.oid != r.oid)].lidar_h) for _, r in g.iterrows()])
    ok = ~np.isnan(sp); x = np.log(g.lidar_h.values[ok]); y = np.log(g.h_photo.values[ok]); z = np.log(sp[ok])
    cal = []
    for _ in range(200):
        i = rng.permutation(len(x)); c, o = i[:20], i[20:]; b, a0 = np.polyfit(y[c], x[c], 1); cal.append(np.median(np.abs(a0 + b * y[o] - x[o])))
    f = lambda v: f"{np.exp(v) - 1:.0%}"
    print(site, len(x), "species", f(np.median(np.abs(z - x))), "photo raw", f(np.median(np.abs(y - x))), "photo 20-ref", f(np.median(cal)))
