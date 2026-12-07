# Held-out test: Ophrys vs control-orchid rate of SAM 3 "insect" hits, ratio with 95% CI from
# resampling taxa (2,000 draws); same for "bee" (reported only); per-species rates. Usage: python sam_test.py heldout_sam.csv
import sys

import numpy as np
import pandas as pd

rng = np.random.default_rng(0)
D = pd.read_csv(sys.argv[1])
D["ctrl"] = D.group.isin(["orchid_control", "orchid_new"])
op, ct = D[D.group == "ophrys"], D[D.ctrl]
for prompt in ("insect", "bee"):
    h = f"n_{prompt}"
    ro, rc = (op[h] > 0).mean(), (ct[h] > 0).mean()
    to, tc = op.taxon.unique(), ct.taxon.unique()
    go, gc = (
        {t: (op[op.taxon == t][h] > 0).values for t in to},
        {t: (ct[ct.taxon == t][h] > 0).values for t in tc},
    )
    boot = []
    for _ in range(2000):
        a = np.concatenate([go[t] for t in rng.choice(to, len(to))]).mean()
        b = np.concatenate([gc[t] for t in rng.choice(tc, len(tc))]).mean()
        boot.append(a / b if b > 0 else np.inf)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print(
        f"{prompt}: ophrys {ro:.3f} ({(op[h] > 0).sum()}/{len(op)}, {len(to)} spp)  control {rc:.3f} "
        f"({(ct[h] > 0).sum()}/{len(ct)}, {len(tc)} genera)  ratio {ro / rc:.2f} [{lo:.2f}, {hi:.2f}]"
        + ("  CLAIM (lower > 2)" if prompt == "insect" and lo > 2 else "")
    )
print(
    D.groupby(["group", "taxon"])
    .apply(
        lambda d: pd.Series(
            {
                "n": len(d),
                "insect": (d.n_insect > 0).mean(),
                "bee": (d.n_bee > 0).mean(),
            }
        )
    )
    .round(2)
    .to_string()
)
