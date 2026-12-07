# Other-models test: per model, held-out Ophrys vs control-orchid rate of insect calls, ratio and 95% CI
# from resampling taxa. Detector thresholds = 10th percentile of first-set insect photos' scores.
# Input: other_scores.csv, emb_<model>_heldout.npz + heldout.csv. Output: results/other_models.txt. Usage: python other_test.py
import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
D = pd.read_csv("other_scores.csv")
H = D[D.set == "heldout"].copy()
calls, notes = {}, []
for m in ("owl", "gdino"):
    thr = np.percentile(D[(D.set == "first") & (D.group == "insect")][m], 10)
    calls[m] = H[m] >= thr
    notes.append(
        f"{m} threshold {thr:.4f} (finds an insect in 90% of first-set insect photos)"
    )
calls["qwen"] = H.qwen.astype(str).str.startswith("yes")
O = pd.read_csv("heldout.csv")
for m in ("bioclip2", "clip_l14"):
    E = np.load(f"emb_{m}_heldout.npz")
    best = (E["img"] @ E["txt"].T).argmax(1)
    calls[m] = pd.Series(best != 3, index=O.file).reindex(H.file).values
out = notes[:]
for m, c in calls.items():
    H["c"] = np.asarray(c, bool)
    op, ct = H[H.group == "ophrys"], H[H.group.isin(["orchid_control", "orchid_new"])]
    go = {t: d.c.values for t, d in op.groupby("taxon")}
    gc = {t: d.c.values for t, d in ct.groupby("taxon")}
    boot = []
    for _ in range(2000):
        a = np.concatenate([go[t] for t in rng.choice(list(go), len(go))]).mean()
        b = np.concatenate([gc[t] for t in rng.choice(list(gc), len(gc))]).mean()
        boot.append(a / b if b > 0 else np.inf)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    ro, rc = op.c.mean(), ct.c.mean()
    out.append(
        f"{m}: ophrys {ro:.3f} ({op.c.sum()}/{len(op)})  control {rc:.3f} ({ct.c.sum()}/{len(ct)})  "
        f"ratio {ro / rc if rc else np.inf:.2f} [{lo:.2f}, {hi:.2f}]  {'PASS' if lo > 2 else 'no claim'}"
    )
open("results/other_models.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
