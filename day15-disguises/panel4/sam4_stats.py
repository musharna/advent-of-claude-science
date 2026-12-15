# PREREG.md parts 2-3 on sam4.csv: crypsis miss rates (relatives gate, hidden = disguised minus relative miss, CI from
# resampling taxa then photos), eyespot "eye" instance counts (reported). Output: sam4.txt. Usage: python sam4_stats.py
import numpy as np
import pandas as pd

from panel4 import PANEL4

D = pd.read_csv("sam4.csv")
rng = np.random.default_rng(0)
out = []
for s, g in D.groupby("system"):
    if PANEL4[s]["kind"] == "crypsis":
        g = g.assign(miss=g.best < 0.5)
        grp = {
            ro: [h.miss.values for _, h in gr.groupby("taxon")]
            for ro, gr in g.groupby("role")
        }

        def boot(ro):
            v = grp[ro]
            return np.concatenate(
                [
                    rng.choice(x, len(x))
                    for x in (v[i] for i in rng.integers(0, len(v), len(v)))
                ]
            ).mean()

        diff = np.array([boot("mimic") - boot("relative") for _ in range(2000)])
        mm, mr = g[g.role == "mimic"].miss.mean(), g[g.role == "relative"].miss.mean()
        lo = np.percentile(diff, 2.5)
        verdict = (
            ("HIDDEN" if lo > 0.10 else "not hidden")
            if mr <= 0.20
            else "gate FAIL (relatives missed > 20%)"
        )
        out.append(
            f"{s:18s} SAM 3 '{PANEL4[s]['truth']}' miss: disguised {mm:.2f} (n {len(g[g.role == 'mimic'])}) vs "
            f"relatives {mr:.2f}, diff CI low {lo:+.2f} -> {verdict}"
        )
    else:
        a = g.groupby("role").n05.apply(lambda x: (x >= 2).mean())
        out.append(
            f"{s:18s} SAM 3 'eye' >= 2 instances: disguised {a.get('mimic', 0):.2f} vs relatives "
            f"{a.get('relative', 0):.2f} (reported)"
        )
print("\n".join(out))
open("sam4.txt", "w").write("\n".join(out) + "\n")
