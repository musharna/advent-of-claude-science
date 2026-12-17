"""Audit day05: load every set once with the study's own loaders and save arrays to arrays.npz (sandbox cwd)."""
import contextlib, io, signal, sys, time
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(580)
import numpy as np
import band_fit, dryad_fit, fred_fit
t0 = time.time()
sets = band_fit.load(); print(f"old sets loaded {time.time()-t0:.0f} s", flush=True)
with contextlib.redirect_stdout(io.StringIO()):
    d, v_new, y_new = dryad_fit.new_data(dryad_fit.old_names())
print(f"new data {len(y_new)} loaded {time.time()-t0:.0f} s", flush=True)
out = {}
for k, (v, y, f) in sets.items():
    out[f"{k}_v"], out[f"{k}_y"], out[f"{k}_f"] = v, y, np.asarray(f, dtype=str)
out["Dryad_v"], out["Dryad_y"], out["Dryad_f"], out["Dryad_set"] = v_new, y_new, d.family.values.astype(str), d.set.values.astype(str)
np.savez_compressed("../arrays.npz", **out); print("saved", flush=True)
