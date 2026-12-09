"""Exploratory (not in PREREG P): CI for the share of wrong answers in the whitest 10% of species, white minus
normal photos; bootstrap over photos within species and group. Reuses 07_white_guesses.py. -> appends results_p.json"""
import json
import runpy
import sys
import numpy as np
sys.argv = ["x"]
g = runpy.run_path("scripts/07_white_guesses.py")
pct, wrong, SP5 = g["pct"], g["wrong"], g["SP5"]
rng = np.random.default_rng(20261209)
def share(d, grp):
    return np.concatenate([pct[d[(grp, s)]] >= 90 for s in SP5]).mean()
bs = []
for _ in range(2000):
    d = {k: v[rng.integers(0, len(v), len(v))] for k, v in wrong.items()}
    bs.append(share(d, "white") - share(d, "normal"))
est = share(wrong, "white") - share(wrong, "normal")
r = json.load(open("results_p.json"))
r["exploratory_top10_diff"] = {"diff": float(est), "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                               "n_wrong_white": int(sum(len(wrong[("white", s)]) for s in SP5)),
                               "n_wrong_normal": int(sum(len(wrong[("normal", s)]) for s in SP5))}
json.dump(r, open("results_p.json", "w"), indent=1)
print("EXPLORATORY", r["exploratory_top10_diff"])
