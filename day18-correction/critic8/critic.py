# critic8: adversarial checks on panel8. Run from panel8 dir (relative npz paths). Writes only to critic8/.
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
NDRAW = 200
res, tgt = [], []
for s, p in SY.items():
    Ls = LV["L1"][s]
    words = np.array(Ls["words"])
    widx = {w: i for i, w in enumerate(words)}
    mimic_names = set()
    for t in p["mimic"]:
        mimic_names |= set(taxon_names_ := [])  # placeholder
    # names of mimic taxa (group, common, sci) from own_strict minus system words
    sysown = {p["truth"], p["broad"]}
    mim_names = (
        set().union(*(Ls["own_strict"][t] for t in p["mimic"] if t in Ls["own_strict"]))
        - sysown
    )
    rel_names = (
        set().union(
            *(Ls["own_strict"][t] for t in p["relative"] if t in Ls["own_strict"])
        )
        - sysown
    )
    mim_only = mim_names - rel_names - Ls["disguise"]
    for tag in MODELS:
        D, E = photos(s, tag)
        wi, TT = TX[tag]
        role, tax = D.role.values, D.taxon.values
        S = E @ TT["T1"][[wi[w] for w in words]].T  # photos x words
        dis_idx = np.array([widx[w] for w in words if w in Ls["disguise"]])
        rng = np.random.default_rng(1)
        # target photos: top-1 words (object/animal targets)
        top = words[S.argmax(1)]
        vc = pd.Series(top[role == "target"]).value_counts().head(6)
        tgt.append(
            dict(
                system=s,
                model=tag,
                n=(role == "target").sum(),
                top="; ".join(f"{k} {n}" for k, n in vc.items()),
                to_mimic_name=np.mean([w in mim_only for w in top[role == "target"]])
                if (role == "target").any()
                else np.nan,
            )
        )
        for r in ("mimic", "relative"):
            ii = np.where(role == r)[0]
            # F1: equalize own and disguise categories to k = min sizes, random subsample, rest of list unchanged
            bF, aF = [], []
            # F2: own vs disguise only, best prompt per category, sizes equalized
            b2 = []
            # G: drop names of mimic taxa (giveaway test); truth/broad kept
            keepG = np.array([w not in mim_only for w in words])
            bG, aG = [], []
            # H: one word per side: system disguise word vs truth/broad and group name, plus all non-own non-disguise words
            for i in ii:
                own = Ls["own"][tax[i]]
                own_idx = np.array([widx[w] for w in words if w in own])
                k = min(len(own_idx), len(dis_idx))
                other = np.ones(len(words), bool)
                other[own_idx] = False
                other[dis_idx] = False
                omax = S[i, other].max()
                fb = fa = f2 = 0
                for _ in range(NDRAW):
                    o = S[i, rng.choice(own_idx, k, replace=False)].max()
                    d = S[i, rng.choice(dis_idx, k, replace=False)].max()
                    m = max(o, d, omax)
                    fb += d == m
                    fa += o == m
                    f2 += d > o
                bF.append(fb / NDRAW)
                aF.append(fa / NDRAW)
                b2.append(f2 / NDRAW)
                w = words[keepG][S[i, keepG].argmax()]
                bG.append(w in Ls["disguise"])
                aG.append(w in own)
            res.append(
                dict(
                    system=s,
                    model=tag,
                    role=r,
                    n=len(ii),
                    k_own_med=np.median(
                        [len(Ls["own"][tax[i]] & set(words)) for i in ii]
                    ),
                    n_dis=len(dis_idx),
                    F1_a=np.mean(aF),
                    F1_b=np.mean(bF),
                    F2_b_vs_a=np.mean(b2),
                    G_a=np.mean(aG),
                    G_b=np.mean(bG),
                    n_mim_only=len(mim_only),
                )
            )
    print(s, flush=True)
R = pd.DataFrame(res).round(3)
R.to_csv(OUT + "fair.csv", index=False)
pd.DataFrame(tgt).round(3).to_csv(OUT + "targets.csv", index=False)
print("DONE")
