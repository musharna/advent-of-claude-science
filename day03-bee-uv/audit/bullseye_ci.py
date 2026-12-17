"""Bootstrap CI for U-Net minus brightness bullseye r across flowers, plus a constant-bullseye baseline.
Usage: python bullseye_ci.py scale_test_rows.csv"""
import csv, signal, sys
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
R = list(csv.DictReader(open(sys.argv[1])))
const = np.mean([float(o["true_be"]) for o in R if o["test"] == "B"])  # Commons mean bullseye (training-side prior)
rng = np.random.default_rng(0)
for T in ("A", "B"):
    S = [o for o in R if o["test"] == T]
    t, u, b = (np.array([float(o[k]) for o in S]) for k in ("true_be", "unet_be", "bright_be"))
    d = [np.corrcoef(u[i], t[i])[0, 1] - np.corrcoef(b[i], t[i])[0, 1]
         for i in (rng.integers(len(t), size=len(t)) for _ in range(5000))]
    lo, hi = np.nanpercentile(d, [2.5, 97.5])
    print(f"Test {T}: n {len(t)}; true bullseye mean {t.mean():+.2f} (neg = dark center, {int((t < 0).sum())} of {len(t)}); "
          f"r diff U-Net - bright 95% CI [{lo:+.2f}, {hi:+.2f}]; |err| U-Net {np.mean(abs(u-t)):.2f}, bright {np.mean(abs(b-t)):.2f}, "
          f"constant {const:+.2f}: {np.mean(abs(const-t)):.2f}")
