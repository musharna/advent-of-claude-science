"""PREREG B tests: the pilot's frozen w on white forms photographed outside project 4388 (visually confirmed, blind).
Needs data/emb_b.npz, data/mask_white_b.json, data/labels_b.json. plantcad2 env. Run from the pilot dir:
python -s scripts/13_offproject.py  -> results_b.json"""

import json
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1800)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from lib import auc, boot_diff, direction, observer_split

# ---- rebuild the pilot's w exactly (07_analyze.py) and check it reproduces the pilot's AUCs
man = json.load(open("data/manifest.json"))
Z = np.load("data/emb.npz")
M = json.load(open("data/mask_white.json"))
ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
man = [x for x in man if x["photo_id"] in ix]
E = Z["emb"][[ix[x["photo_id"]] for x in man]]
sp = np.array([x["species"] for x in man])
y = np.array([x["label"] for x in man])
grp = np.array([x["group"] for x in man])
users = np.array([x["user_id"] for x in man])
mw = np.array([M[str(x["photo_id"])].get("mask_white", np.nan) for x in man])
bi = np.flatnonzero(grp == "build")
A = observer_split(users[bi])
w = direction(E[bi[A]], y[bi[A]])
np.save("data/w.npy", w)
s = E @ w
P = json.load(open("results.json"))
assert abs(auc(s[bi[~A]], y[bi[~A]]) - P["t1"]["auc"]) < 1e-6, (
    "rebuilt w does not reproduce the held-out squirrel AUC"
)
for r in P["t2_t3"]:
    k = sp == r["species"]
    assert abs(auc(s[k], y[k]) - r["auc_w"]) < 1e-6, (
        f"rebuilt w differs on {r['species']}"
    )
print("positive control: rebuilt w reproduces the pilot AUCs")

# ---- normals: pilot normals (squirrel: half B only)
hb = np.zeros(len(man), bool)
hb[bi[~A]] = True
norm = (y == 0) & ((grp == "transfer") | ((grp == "build") & hb))

# ---- off-project set, labels frozen before this script runs
mb = json.load(open("data/manifest_b.json"))
Zb = np.load("data/emb_b.npz")
Mb = json.load(open("data/mask_white_b.json"))
L = json.load(open("data/labels_b.json"))  # photo_id -> Y/N/U
ixb = {int(p): i for i, p in enumerate(Zb["photo_id"])}
mb = [x for x in mb if x["photo_id"] in ixb and L.get(str(x["photo_id"])) == "Y"]
Eb = Zb["emb"][[ixb[x["photo_id"]] for x in mb]]
sb = Eb @ w
spb = np.array([x["species"] for x in mb])
kind = np.array([x["kind"] for x in mb])
mwb = np.array([Mb[str(x["photo_id"])].get("mask_white", np.nan) for x in mb])

R = {"n_label": {k: sum(1 for v in L.values() if v == k) for k in "YNU"}}
pilot_auc = {r["species"]: r["auc_w"] for r in P["t2_t3"]}
pilot_auc["Sciurus carolinensis"] = P["t1"]["auc"]
rows, cs, cy, cstr, cm_w, cm_mw, cm_y, cm_str = [], [], [], [], [], [], [], []
for t in dict.fromkeys(spb[kind == "white"]):
    kw = (spb == t) & (kind == "white")
    kn = norm & (sp == t)
    v = np.r_[sb[kw], s[kn]]
    yy = np.r_[np.ones(kw.sum()), np.zeros(kn.sum())]
    vm = np.r_[mwb[kw], mw[kn]]
    powered = int(kw.sum()) >= 25
    rows.append(
        dict(
            species=t,
            n_white=int(kw.sum()),
            n_norm=int(kn.sum()),
            powered=powered,
            auc_w=auc(v, yy),
            pilot_project_auc_w=pilot_auc.get(t),
        )
    )
    if powered:
        med = np.median(s[kn])
        cs += list(v - med)
        cy += list(yy)
        cstr += [t] * len(v)
        ok = np.isfinite(vm)
        cm_w += list((v - med)[ok])
        cm_mw += list((vm - np.median(mw[kn][np.isfinite(mw[kn])]))[ok])
        cm_y += list(yy[ok])
        cm_str += [t] * int(ok.sum())
R["per_species"] = rows
cs, cy, cstr = np.array(cs), np.array(cy), np.array(cstr)
pt = auc(cs, cy)
rng = np.random.default_rng(3)
keys = np.char.add(cstr, cy.astype(int).astype(str))
groups = [np.flatnonzero(keys == k) for k in np.unique(keys)]
bs = []
for _ in range(1000):
    i = np.concatenate([rng.choice(g, len(g)) for g in groups])
    bs.append(auc(cs[i], cy[i]))
lo, hi = np.percentile(bs, [2.5, 97.5])
verdict = (
    "COAT" if pt >= 0.80 and lo >= 0.75 else ("PHOTO STYLE" if pt <= 0.65 else "MIXED")
)
R["primary"] = dict(
    pooled_centered_auc_w=pt, ci=[float(lo), float(hi)], verdict=verdict
)
cm_w, cm_mw, cm_y = map(np.array, (cm_w, cm_mw, cm_y))
R["secondary"] = dict(
    n=len(cm_y),
    centered_auc_w=auc(cm_w, cm_y),
    centered_auc_maskwhite=auc(cm_mw, cm_y),
    diff_ci=list(boot_diff(cm_w, cm_mw, cm_y, strata=np.array(cm_str))),
)
km = kind == "melanistic"
kn = norm & (sp == "Sciurus carolinensis")
R["melanistic"] = (
    dict(
        n=int(km.sum()),
        auc_w=auc(np.r_[sb[km], s[kn]], np.r_[np.ones(km.sum()), np.zeros(kn.sum())]),
    )
    if km.sum() >= 5
    else None
)
json.dump(R, open("results_b.json", "w"), indent=1)
for k, v in R.items():
    print(k, v)
