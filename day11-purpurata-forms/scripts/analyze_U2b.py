"""Pre-registered U2b scoring (PREREG_U2b.md). Reuses analyze.py's task/oof/score_axis verbatim (exec of that slice);
new here: plant-level groups, per-plant cap, class dominance rule, group-block label shuffle, secondary re-scorings.
Usage: python -s scripts/analyze_U2b.py data/manifest_U2b.csv data/emb_U2b.npz results/results_U2b.json"""

import collections
import csv
import json
import os
import signal
import sys

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(4 * 3600)
import warnings

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
MIN_N, MIN_G, REPS, NPERM, NBOOT = 20, 6, 3, 30, 2000  # as U2
MAX_SHARE, CAP, NGS, COS, COS_ALT = 0.5, 10, 10, 0.97, 0.95  # U2b additions (PREREG_U2b.md); COS_ALT = secondary
man = list(csv.DictReader(open(sys.argv[1])))
E = np.load(sys.argv[2])
assert list(E["id"]) == [m["id"] for m in man], "manifest/embedding order mismatch"
keep = E["ok"].astype(bool)
FEATS = {k: E[k] for k in ("orchidclip", "bioclip2", "hist_global", "hist_grid")}
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze.py")).read()
exec(_src[_src.index("def task("): _src.index("\nR = {")])  # task, bal_acc, _lr, oof, correct_frac, boot_ba, score_axis
n = len(man)
sp = np.array([m["species"] for m in man])
owner = np.array([m["owner"] for m in man])


class UF:
    def __init__(s, n):
        s.p = list(range(n))

    def find(s, i):
        while s.p[i] != i:
            s.p[i] = s.p[s.p[i]]
            i = s.p[i]
        return i

    def union(s, a, b):
        s.p[s.find(a)] = s.find(b)

    def groups(s):
        return np.array([s.find(i) for i in range(n)])


# ---- near-duplicates (U2 rule: dHash Hamming <= 6, first earlier non-dup photo wins), collapsed to one photo
bits = np.unpackbits(E["dhash"], axis=1).astype(bool)
dup, dup_pairs, ncross = np.zeros(n, bool), [], 0
for i in range(n):
    if not keep[i]:
        continue
    c = np.where(((bits[:i] != bits[i]).sum(1) <= 6) & keep[:i] & ~dup[:i])[0]
    if len(c):
        dup[i] = True
        dup_pairs.append((i, int(c[0])))
        ncross += owner[i] != owner[c[0]]
base = keep & ~dup
# ---- G1 photographer groups (U2): owner + near-dup merges
uf1 = UF(n)
first = {}
for i in range(n):
    uf1.union(i, first.setdefault(owner[i], i))
for a, b in dup_pairs:
    uf1.union(a, b)
G1 = uf1.groups()
# ---- G2 plant-level groups: G1 + quoted cultivar name + "cultivo" series stem (within species) + OrchidCLIP cos >= COS
Z = FEATS["orchidclip"] / np.linalg.norm(FEATS["orchidclip"], axis=1, keepdims=True).clip(1e-9)


def plant_groups(T):
    uf2 = UF(n)
    uf2.p = list(G1)
    merges = collections.Counter()
    for key in ("cultivar", "stem"):
        first = {}
        for i, m in enumerate(man):
            for v in [x for x in m[key].split("|") if x]:
                j = first.setdefault((m["species"], v), i)
                if uf2.find(i) != uf2.find(j):
                    merges[key] += 1
                uf2.union(i, j)
    for s in ("purpurata", "intermedia"):
        ids = np.where(base & (sp == s))[0]
        S = Z[ids] @ Z[ids].T
        a, b = np.where(np.triu(S >= T, 1))
        for x, y in zip(ids[a], ids[b]):
            if uf2.find(x) != uf2.find(y):
                merges["cosine"] += 1
            uf2.union(x, y)
    return uf2.groups(), dict(merges)


G2, merges = plant_groups(COS)
G2alt, merges_alt = plant_groups(COS_ALT)
# ---- per-plant cap: <= CAP photos per (owner, plant key, label combination), random seed 0, among non-dup photos
AXS = {"purpurata": ("lipcolor", "petal", "lippattern"), "intermedia": ("lipcolor", "icolor", "ipattern")}
capped, cnt = np.zeros(n, bool), collections.Counter()
for i in np.random.default_rng(0).permutation(n):
    if base[i]:
        m = man[i]
        k = (m["owner"], m["cultivar"] or m["stem"], m["species"], tuple(m[a] for a in AXS[m["species"]]))
        cnt[k] += 1
        capped[i] = cnt[k] <= CAP
gc, gca = collections.Counter(G2[base]), collections.Counter(G2alt[base])
R = {"groups_G2_cos095": len(gca), "largest_G2_cos095": gca.most_common(1)[0][1], "merges_G2_cos095": merges_alt,
     "n": n, "unreadable": int((~keep).sum()), "near_dups": int(dup.sum()), "cross_owner_dups": int(ncross),
     "groups_G1": len(set(G1[base])), "groups_G2": len(set(G2[base])), "merges_G2": dict(merges),
     "largest_G2_group": gc.most_common(1)[0][1], "photos_base": int(base.sum()), "photos_capped": int(capped.sum())}
print(json.dumps(R), flush=True)


def task2(mask, labels):
    """U2 task() + dominance rule: drop a class whose largest group holds > MAX_SHARE of its photos"""
    idx, y, ok, counts = task(mask, labels)
    drop = []
    for k in ok:
        gk = collections.Counter(grp[idx[y == k]])
        counts[k]["max_group_share"] = max(gk.values()) / sum(gk.values())
        if counts[k]["max_group_share"] > MAX_SHARE:
            drop.append(k)
    cl = [k for k in ok if k not in drop]
    sel = np.isin(y, cl)
    return idx[sel], y[sel], cl, counts, drop


def run(name, G, usemask, rows, labels, perms=False, models=("orchidclip", "bioclip2")):
    global grp, use
    grp, use = G, usemask
    idx, y, cl, counts, drop = task2(rows, labels)
    out = dict(counts=counts, dropped_dominance=drop)
    if len(cl) >= 2:
        out.update(score_axis(name, idx, y, cl, models=models, perms=perms))
        out["_idx"] = idx.tolist()
    else:
        out.update(untestable=True, classes=cl)
        print(name, "untestable", cl, drop, flush=True)
    return out


def group_shuffle(idx, y, classes):
    """K-group: each group's majority label permuted among groups; OrchidCLIP, fixed C. Grouped split must be at
    chance; the photo-level split (positive arm) should beat chance by memorizing groups."""
    g = grp[idx]
    ug = np.unique(g)
    maj = [collections.Counter(y[g == u]).most_common(1)[0][0] for u in ug]
    pos = {u: k for k, u in enumerate(ug)}
    X = FEATS["orchidclip"][idx]
    res = {"grouped": [], "photo": [], "chance": []}
    for r in range(NGS):
        perm = np.random.default_rng(500 + r).permutation(len(ug))
        ys = np.array([maj[perm[pos[x]]] for x in g])
        cls = sorted(set(ys))
        res["chance"].append(1 / len(cls))
        res["grouped"].append(bal_acc(ys, oof(X, ys, g, 200 + r, grouped=True, fixed_c=0.1), cls))
        res["photo"].append(bal_acc(ys, oof(X, ys, g, 200 + r, grouped=False, fixed_c=0.1), cls))
    res = {k: float(np.mean(v)) for k, v in res.items()}
    print("group_shuffle", res, flush=True)
    return res


L = {a: [m.get(a, "") for m in man] for a in ("lipcolor", "petal", "lippattern", "icolor", "ipattern")}
pur, inter = sp == "purpurata", sp == "intermedia"
PRIMARY = [("lipcolor", pur), ("petal", pur), ("lippattern", pur), ("icolor", inter), ("ipattern", inter)]
R["primary"] = {}
for ax, rows in PRIMARY:
    r = run(ax, G2, capped, rows, L[ax], perms=True)
    if not r.get("untestable"):
        grp, use = G2, capped
        r["group_shuffle"] = group_shuffle(np.array(r["_idx"]), np.array([L[ax][i] for i in r["_idx"]]), r["classes"])
    R["primary"][ax] = r
# ---- K-plant: species, balanced subsample of capped rows, plant-level groups
rng = np.random.default_rng(7)
pi, ii = np.where(pur & capped)[0], np.where(inter & capped)[0]
m_ = min(len(pi), len(ii))
kidx = np.sort(np.concatenate([rng.choice(pi, m_, replace=False), rng.choice(ii, m_, replace=False)]))
grp, use = G2, capped
R["planted_species"] = score_axis("planted_species", kidx, sp[kidx], ["intermedia", "purpurata"], perms=False)
lab = np.array(L["lipcolor"])
aidx = np.array([i for i in np.where(pur & capped)[0] if lab[i] and "|" not in lab[i]])
R["planted_alba"] = score_axis("planted_alba", aidx, np.where(lab[aidx] == "alba", "alba", "colored"), ["alba", "colored"], perms=False)
# ---- secondary (no verdict weight)
title_only = {a: [v if m.get(f"src_{a}") == "title" else "" for v, m in zip(L[a], man)] for a in L}
in_u2 = np.array([m["in_u2"] == "1" for m in man])
R["secondary"] = {}
for ax, rows in PRIMARY:
    R["secondary"][ax] = {
        "photographer_groups": run(f"{ax}/G1", G1, capped, rows, L[ax]),
        "no_cap": run(f"{ax}/nocap", G2, base, rows, L[ax]),
        "title_only": run(f"{ax}/title", G2, capped, rows, title_only[ax]),
        "u2_rows_plant": run(f"{ax}/u2rows", G2, base, rows & in_u2, L[ax]),
        "cos095_groups": run(f"{ax}/cos095", G2alt, capped, rows, L[ax]),
    }
R["secondary"]["intermedia_u2_6forms"] = run("intermedia_u2_6forms", G2, capped, inter, L["lipcolor"])


# ---- verdicts (PREREG_U2b rule, primary model OrchidCLIP)
def verdict(color_ax, pattern_axes):
    A, P = R["primary"], "orchidclip"
    tested = [a for a in [color_ax] + pattern_axes if not A[a].get("untestable")]
    ctrl = R["planted_species"][P]["ba"] >= 0.90 and all(
        A[a][P]["shuffled_mean"] <= A[a]["chance"] + 0.05 and A[a]["group_shuffle"]["grouped"] <= A[a]["group_shuffle"]["chance"] + 0.05
        for a in tested)
    if not A[color_ax].get("untestable"):
        gs = A[color_ax]["group_shuffle"]
        ctrl = ctrl and gs["photo"] > gs["chance"] + 0.05  # positive arm: the shuffle can see a group leak
    c = A[color_ax]
    pat = [A[a] for a in pattern_axes if not A[a].get("untestable")]
    if not ctrl or c.get("untestable"):
        return "BLOCKED", bool(ctrl)
    if c[P]["pass"] and any(a[P]["pass"] for a in pat):
        return "SIGNAL", True
    if c[P]["clean_fail"] or (c[P]["pass"] and pat and all(a[P]["clean_fail"] for a in pat)):
        return "NULL", True
    return "UNCLEAR", True


R["verdict_purpurata"], R["controls_ok_purpurata"] = verdict("lipcolor", ["petal", "lippattern"])
R["verdict_intermedia"], R["controls_ok_intermedia"] = verdict("icolor", ["ipattern"])
os.makedirs(os.path.dirname(sys.argv[3]), exist_ok=True)
np.savez(sys.argv[3].replace(".json", "_groups.npz"), G1=G1, G2=G2, G2alt=G2alt, dup=dup, capped=capped, keep=keep)
json.dump(R, open(sys.argv[3], "w"), indent=1, default=str)
print("VERDICT purpurata", R["verdict_purpurata"], "intermedia", R["verdict_intermedia"])
