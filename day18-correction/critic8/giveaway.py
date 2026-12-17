# critic8: FOOLED verdicts (panel8 rule and bootstrap) when the photo's own specific names are removed.
# G  = L1 minus names (group, common, scientific) held only by mimic taxa; truth/broad, relatives' names kept.
# G2 = L1 minus names of every mimic and relative taxon; truth, broad, distractors, disguise kept.
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(840)
os.environ.pop("P8_DEBUG", None)
import numpy as np
import pandas as pd

exec(open("test1.py").read().split("rows, tops, hov = [], [], []")[0])
OUT = "/home/mjarnold/advent-work/mimics/critic8/"
out = []
for s, p in SY.items():
    Ls = LV["L1"][s]
    sysown = {p["truth"], p["broad"]}
    nm = lambda ts: (
        set().union(*(Ls["own_strict"][t] for t in ts if t in Ls["own_strict"]))
        - sysown
    )
    mim, rel = nm(p["mimic"]), nm(p["relative"])
    var = {"G": mim - rel - Ls["disguise"], "G2": (mim | rel) - Ls["disguise"]}
    D0, _ = photos(s, "clip_l14")
    DR = draws(D0, np.random.default_rng(0))
    role, tax = D0.role.values, D0.taxon.values
    for vn, drop in var.items():
        words = np.array([w for w in Ls["words"] if w not in drop])
        for tag in MODELS:
            D, E = photos(s, tag)
            wi, TT = TX[tag]
            top = words[(E @ TT["T1"][[wi[w] for w in words]].T).argmax(1)]
            cat = np.array(
                [
                    category(w, Ls["own"][t], Ls["disguise"], Ls["organism"])
                    if r != "target"
                    else "x"
                    for w, t, r in zip(top, tax, role)
                ]
            )
            X = np.column_stack([cat == c for c in "abcd"]).astype(float)
            B = {
                r: np.array([X[i].mean(0) for i in DR[r]])
                for r in ("mimic", "relative")
            }
            bt = rr(B["mimic"][:, 1], B["relative"][:, 1])
            m, rl = X[role == "mimic"].mean(0), X[role == "relative"].mean(0)
            lo = np.percentile(bt, 2.5, method="lower")
            vc = pd.Series(top[role == "mimic"]).value_counts().head(3)
            out.append(
                dict(
                    variant=vn,
                    system=s,
                    model=tag,
                    n_drop=len(drop),
                    mimic_a=m[0],
                    mimic_b=m[1],
                    mimic_b_lo=np.percentile(B["mimic"][:, 1], 2.5),
                    mimic_b_hi=np.percentile(B["mimic"][:, 1], 97.5),
                    relative_a=rl[0],
                    relative_b=rl[1],
                    ratio_lo=lo,
                    fooled=bool(lo > 2 and m[1] >= 0.10),
                    top="; ".join(f"{k} {n}" for k, n in vc.items()),
                )
            )
    print(s, flush=True)
pd.DataFrame(out).round(3).to_csv(OUT + "giveaway.csv", index=False)
print("DONE")
