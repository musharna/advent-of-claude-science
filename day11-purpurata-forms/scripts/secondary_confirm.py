"""Descriptive extras for RESULTS_confirm.md (no verdict weight): lip-pattern predictions for the anellata test photos
(OrchidCLIP, rule-B lip-pattern training rows), and intermedia pattern recall split by Carlos Gomes term (aquinii vs flamea).
Usage: python -s scripts/secondary_confirm.py"""
import collections, csv, json, sys
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
_s = open("scripts/score_confirm.py").read()
CS = (0.001, 0.01, 0.1, 1.0)
exec(_s[_s.index("def fit("):_s.index("def boot(")])
man = list(csv.DictReader(open("data/manifest_U2b.csv"))); E = np.load("data/emb_U2b.npz")
RB = json.load(open("results/results_U2bB.json")); G = np.load("results/results_U2bB_groups.npz")["G2"]
C = [r for r in csv.DictReader(open("data/confirm/manifest.tsv"), delimiter="\t") if r["path"]]
EC = np.load("data/emb_confirm.npz"); f = "orchidclip"
out = {}
for ax, lab_ax, sp in (("lippattern", "lippattern", "purpurata"), ("ipattern", "ipattern", "intermedia")):
    tr = np.array(RB["primary"][ax]["_idx"]); ytr = np.array([man[i][ax] for i in tr])
    pf, c = fit(E[f][tr], ytr, G[tr])
    te = np.array([i for i, r in enumerate(C) if r["in_confirm"] == "1" and r["taxon"] == sp and r[lab_ax] and "|" not in r[lab_ax]], int)
    p = pf(EC[f][te])
    if ax == "lippattern":
        out["anellata_pred"] = dict(collections.Counter(p[[C[i]["lippattern"] == "anellata" for i in te]]))
    else:
        for term in ("aquinii", "flamea"):
            m = np.array([C[i]["ipattern"] == "aquinii" and term in C[i]["cg_forms"].split("|") for i in te])
            out[f"aquinii_rows_cg_{term}"] = dict(n=int(m.sum()), pred=dict(collections.Counter(p[m])))
        m = np.array([C[i]["ipattern"] == "marginata" for i in te])
        out["marginata_pred"] = dict(collections.Counter(p[m]))
        m = np.array([C[i]["ipattern"] in ("orlata", "marginata") for i in te])
        out["orlata+marginata_merged_recall"] = float(np.mean(np.isin(p[m], ["orlata", "marginata"])))
print(json.dumps(out, default=str))
