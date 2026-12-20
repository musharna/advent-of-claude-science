"""Shared loader for the audit: rebuilds the scorer's training directions and AOS plant table (logic copied from
../score_one_coerulea.py, no edits). Import with cwd = ../ (one_coerulea)."""
import csv, os
import numpy as np
from scipy.stats import rankdata

BASE = "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea"
LIGHT = ("alba", "semialba")
D19 = "/home/mjarnold/advent-of-claude-science/day19-color-forms/round1/results/preds_real.csv"
M = list(csv.DictReader(open(f"{BASE}/../data/manifest.csv")))
z = np.load(f"{BASE}/../data/emb_transfer.npz")
F = np.load("/home/mjarnold/advent-work/audit-day20/science/fg_feats.npz")
assert [r["id"] for r in M] == list(z["id"]) == list(F["te_id"])
E = z["orchidclip"]; H = np.sqrt(np.clip(F["te"][:, :578], 0, None)); S = F["te"][:, 578:]
sp = np.array([r["species"] for r in M]); fm = np.array([r["form"] for r in M]); ow = np.array([r["owner"] for r in M])

def collapse(idx):
    keep = []
    for i in idx:
        if not keep or (E[keep] @ E[i]).max() <= 0.95:
            keep.append(i)
    return np.array(keep, int)

def gmean(X, idx):
    return np.mean([X[idx[ow[idx] == o]].mean(0) for o in np.unique(ow[idx])], 0)

def unit(v): return v / np.linalg.norm(v)

SRC, DIR_E, DIR_H, CIDX, LIDX = [], {}, {}, {}, {}
for s in sorted(set(sp)):
    c = collapse(np.where((sp == s) & (fm == "coerulea"))[0])
    lt = collapse(np.where((sp == s) & np.isin(fm, LIGHT))[0])
    if len(c) >= 30 and len(lt) >= 10 and len(set(ow[c])) >= 3 and len(set(ow[lt])) >= 3:
        SRC.append(s); CIDX[s], LIDX[s] = c, lt
        DIR_E[s] = unit(gmean(E, c) - gmean(E, lt)); DIR_H[s] = unit(gmean(H, c) - gmean(H, lt))

def shared(D, t): return unit(np.mean([D[s] for s in SRC if s != t], 0))

P = list(csv.DictReader(open(D19)))
zf = np.load("/home/mjarnold/advent-work/color-forms-family/data/emb_family.npz")
row = {i: k for k, i in enumerate(zf["id"])}
fa = np.load(f"{BASE}/fg_aos.npz"); assert list(fa["id"]) == [p["id"] for p in P]
EA = zf["orchidclip"][[row[p["id"]] for p in P]]
HA = np.sqrt(np.clip(fa["f"][:, :578], 0, None)); SA = fa["f"][:, 578:]
plants = {}
for k, p in enumerate(P):
    plants.setdefault((p["species"], p["plant"]), {"rows": [], "rec": p["recorded"]})["rows"].append(k)
# PLANTS: list of dicts for the 8 targets (species with >=5 coerulea and >=5 light plants)
cnt = {}
for (s, pl), v in plants.items():
    if v["rec"] == "coerulea" or v["rec"] in LIGHT:
        cnt.setdefault(s, {"c": 0, "l": 0})["c" if v["rec"] == "coerulea" else "l"] += 1
TGT = sorted(s for s, c in cnt.items() if c["c"] >= 5 and c["l"] >= 5)
PL = [dict(species=s, plant=pl, rec=v["rec"], rows=v["rows"]) for (s, pl), v in plants.items()
      if s in TGT and (v["rec"] == "coerulea" or v["rec"] in LIGHT)]

def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    if len(pos) == 0 or len(neg) == 0: return np.nan
    r = rankdata(np.r_[pos, neg])
    return (r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))

def plant_scores(t):
    """Per-plant features for target t, matching the scorer."""
    we, wh = shared(DIR_E, t), shared(DIR_H, t)
    out = []
    for p in PL:
        if p["species"] != t: continue
        r = p["rows"]
        out.append(dict(p, orchidclip=EA[r].mean(0) @ we, flower_hist=HA[r].mean(0) @ wh,
                        blue_violet=SA[r, 5].mean(), less_red_magenta=-SA[r, 7].mean()))
    return out
