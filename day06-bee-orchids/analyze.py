# Scores from emb_<model>.npz + photos.csv: image-only insect score (leave-own-genus-out controls),
# text score, Q1 AUC with taxon-resampled CI, insect-vs-orchid control, per-species medians (Q2), Q3/Q3b pollinators.
# Output: results/scores_<model>.csv (per photo), results/species_<model>.csv, results/summary.txt. Usage: python analyze.py [CSV SUFFIX]
import os

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

rng = np.random.default_rng(0)
os.makedirs("results", exist_ok=True)
import sys

CSV, SUF = (sys.argv[1:3] + ["photos.csv", ""][len(sys.argv) - 1:])[:2]
P = pd.read_csv(CSV)
pol = pd.read_excel("joffard2018/orchid-pollinator_data.xlsx").dropna(
    subset=["Orchid_species", "Pollinator_species"]
)
pol = pol[pol.Orchid_species.str.startswith("Ophrys")]
pol["sp"] = pol.Orchid_species.str.replace("_", " ")
pol["g"] = pol.Pollinator_species.str.split("_").str[0]
pg = pol.groupby("sp").g.agg(lambda s: set(s))
out = []


def auc_ci(a, b, ta, tb, n=2000):
    """AUC of scores a over b, CI by resampling taxa (ta, tb = taxon label per score)."""
    ua, ub = np.unique(ta), np.unique(tb)
    boot = []
    for _ in range(n):
        sa = rng.choice(ua, len(ua))
        sb = rng.choice(ub, len(ub))
        xa = np.concatenate([a[ta == t] for t in sa])
        xb = np.concatenate([b[tb == t] for t in sb])
        boot.append(
            roc_auc_score(np.r_[np.ones(len(xa)), np.zeros(len(xb))], np.r_[xa, xb])
        )
    return roc_auc_score(
        np.r_[np.ones(len(a)), np.zeros(len(b))], np.r_[a, b]
    ), *np.percentile(boot, [2.5, 97.5])


for tag in ("bioclip2", "clip_l14"):
    E = np.load(f"emb_{tag}{SUF}.npz")
    X, T = E["img"], E["txt"]
    g, tax = P.group.values, P.taxon.values
    ins, orc = g == "insect", g == "orchid_control"
    s = np.empty(len(P))
    for i in range(len(P)):
        mi = ins & (tax != tax[i])
        mo = orc & (tax != tax[i])
        s[i] = X[i] @ X[mi].mean(0) / np.linalg.norm(X[mi].mean(0)) - X[i] @ X[mo].mean(
            0
        ) / np.linalg.norm(X[mo].mean(0))
    logit = E["scale"] * X @ T.T
    pr = np.exp(logit - logit.max(1, keepdims=True))
    pr /= pr.sum(1, keepdims=True)
    D = P.assign(
        score=s, p_bee=pr[:, 0], p_wasp=pr[:, 1], p_fly=pr[:, 2], p_insect=1 - pr[:, 3]
    )
    for gen in ("Andrena", "Eucera", "Argogorytes"):
        m = X[tax == gen].mean(0)
        D[f"cos_{gen}"] = X @ m / np.linalg.norm(m)
    D.to_csv(f"results/scores_{tag}{SUF}.csv", index=False)
    op = g == "ophrys"
    out.append(
        f"== {tag}  photos: ophrys {op.sum()} ({len(set(tax[op]))} spp), orchid ctrl {orc.sum()}, insect {ins.sum()}"
    )
    out.append(
        "control insect vs orchid AUC %.3f [%.3f, %.3f]"
        % auc_ci(s[ins], s[orc], tax[ins], tax[orc])
    )
    out.append(
        "Q1 ophrys vs orchid AUC (image) %.3f [%.3f, %.3f]"
        % auc_ci(s[op], s[orc], tax[op], tax[orc])
    )
    out.append(
        "Q1 ophrys vs orchid AUC (text p_insect) %.3f [%.3f, %.3f]"
        % auc_ci(D.p_insect.values[op], D.p_insect.values[orc], tax[op], tax[orc])
    )
    S = (
        D.groupby(["group", "taxon"])
        .agg(
            n=("score", "size"),
            score=("score", "median"),
            p_insect=("p_insect", "median"),
            cos_Andrena=("cos_Andrena", "median"),
            cos_Eucera=("cos_Eucera", "median"),
            cos_Argogorytes=("cos_Argogorytes", "median"),
        )
        .reset_index()
    )
    S["pollinators"] = S.taxon.map(lambda t: ",".join(sorted(pg.get(t, set()))))
    S.sort_values("score", ascending=False).to_csv(
        f"results/species_{tag}{SUF}.csv", index=False
    )
    so = S[S.group == "ophrys"]
    wasp = so[so.pollinators.str.contains("Argogorytes|Dasyscolia|Campsoscolia")]
    out.append(
        f"Q3 wasp-pollinated species with photos: {len(wasp)} ({', '.join(wasp.taxon)})"
    )
    a = so[so.pollinators == "Andrena"]
    e = so[so.pollinators == "Eucera"]
    d_a = (a.cos_Andrena - a.cos_Eucera).values
    d_e = (e.cos_Eucera - e.cos_Andrena).values
    obs = d_a.mean() + d_e.mean()
    allv = np.r_[a.cos_Andrena - a.cos_Eucera, e.cos_Andrena - e.cos_Eucera]
    lab = np.r_[np.ones(len(a)), np.zeros(len(e))]

    def stat(l):
        return allv[l == 1].mean() - allv[l == 0].mean()

    perm = np.array([stat(rng.permutation(lab)) for _ in range(10000)])
    out.append(
        f"Q3b Andrena-only {len(a)} spp, Eucera-only {len(e)} spp; own-minus-other mean {d_a.mean():+.4f} / {d_e.mean():+.4f}; "
        f"perm p {(np.sum(perm >= stat(lab)) + 1) / 10001:.4f}"
    )
open(f"results/summary{SUF}.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
