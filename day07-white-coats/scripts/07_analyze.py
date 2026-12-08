"""All PREREG tests. plantcad2 env. Usage: python -s 07_analyze.py  (paths fixed below; run from pilot dir)"""

import json
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1800)

import numpy as np
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, sys.path[0])
from lib import auc, boot_diff, direction, null_dirs, observer_split, pct
from PIL import Image, ImageDraw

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
sub = np.array([x["aberrant"] or "" for x in man])
br = np.array([M[str(x["photo_id"])].get("brightness", np.nan) for x in man])
mw = np.array([M[str(x["photo_id"])].get("mask_white", np.nan) for x in man])
hasm = np.isfinite(mw)
R = {}
# embedding sanity: nearest-centroid species accuracy, normal photos, 5-fold
nm = np.flatnonzero(y == 0)
fold = np.random.default_rng(0).integers(0, 5, len(nm))
hit = 0
for f in range(5):
    tr, te = nm[fold != f], nm[fold == f]
    S = sorted(set(sp[tr]))
    C = np.stack([E[tr][sp[tr] == s].mean(0) for s in S])
    hit += (np.array(S)[np.argmax(E[te] @ C.T, 1)] == sp[te]).sum()
R["sanity_nc_acc"] = hit / len(nm)
print("SANITY nearest-centroid acc", round(R["sanity_nc_acc"], 3))
if R["sanity_nc_acc"] < 0.90:
    sys.exit("FAIL sanity: embeddings/order broken")
# Test 1
bi = np.flatnonzero(grp == "build")
A = observer_split(users[bi])
w = direction(E[bi[A]], y[bi[A]])
s = E @ w
HB = bi[~A]
R["t1"] = {
    "auc": auc(s[HB], y[HB]),
    "nA": [int(y[bi[A]].sum()), int((y[bi[A]] == 0).sum())],
    "nB": [int(y[HB].sum()), int((y[HB] == 0).sum())],
    "auc_B_brightness": auc(br[HB], y[HB]),
    "auc_B_maskwhite": auc(mw[HB][hasm[HB]], y[HB][hasm[HB]]),
}
print("T1", R["t1"])
N = null_dirs(E.shape[1])
SN = E @ N.T
TR = [s_ for s_ in dict.fromkeys(sp[grp == "transfer"])]
POW = [t for t in TR if t != "Plethodon cinereus"]
rows = []
for t in TR:
    k = sp == t
    km = k & hasm
    nul = [auc(SN[k, j], y[k]) for j in range(200)]
    sauc = lambda v, yy: (
        auc(v, yy) if (yy == 1).sum() >= 3 and (yy == 0).sum() >= 3 else float("nan")
    )  # too few masked photos -> NaN
    a = auc(s[k], y[k])
    lo, hi = (
        boot_diff(s[km], mw[km], y[km])
        if np.isfinite(sauc(mw[km], y[km]))
        else (float("nan"),) * 2
    )
    rows.append(
        dict(
            species=t,
            n_white=int(y[k].sum()),
            n_norm=int((y[k] == 0).sum()),
            auc_w=a,
            null_pct=pct(a, nul),
            null_max=max(nul),
            auc_bright=auc(br[k], y[k]),
            mask_cov=float(hasm[k].mean()),
            n_white_masked=int(y[km].sum()),
            auc_w_masked=sauc(s[km], y[km]),
            auc_maskwhite=sauc(mw[km], y[km]),
            d_w_mw_ci=[lo, hi],
            auc_w_nominor=sauc(
                s[k & (sub != "minor leucistic")], y[k & (sub != "minor leucistic")]
            ),
            auc_mw_nominor=sauc(
                mw[km & (sub != "minor leucistic")], y[km & (sub != "minor leucistic")]
            ),
            passed=bool(a >= 0.75 and pct(a, nul) >= 95),
        )
    )
R["t2_t3"] = rows
R["t2_pass_count"] = sum(r["passed"] for r in rows if r["species"] in POW)
for r in rows:
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
# Test 4
tw = np.isin(sp, POW) & (y == 1)
hn = grp == "hardneg"
tw_m, hn_m = tw & hasm, hn & hasm
lab4 = np.r_[np.ones(tw.sum()), np.zeros(hn.sum())]
lab4m = np.r_[np.ones(tw_m.sum()), np.zeros(hn_m.sum())]
R["t4"] = {
    "auc_w": auc(np.r_[s[tw], s[hn]], lab4),
    "auc_w_masked": auc(np.r_[s[tw_m], s[hn_m]], lab4m),
    "auc_maskwhite": auc(np.r_[mw[tw_m], mw[hn_m]], lab4m),
    "auc_bright": auc(np.r_[br[tw], br[hn]], lab4),
    "per_hardneg": {
        h: {
            "w_median_pctile_in_transfer_whites": pct(np.median(s[sp == h]), s[tw]),
            "mw_median_pctile_in_transfer_whites": pct(
                np.nanmedian(mw[sp == h]), mw[tw_m]
            ),
            "w_median_pctile_in_transfer_normals": pct(
                np.median(s[sp == h]), s[np.isin(sp, POW) & (y == 0)]
            ),
            "mask_cov": float(hasm[sp == h].mean()),
        }
        for h in dict.fromkeys(sp[hn])
    },
}
print("T4", json.dumps(R["t4"], indent=0))
# Test 5 (+ verdict) on the pooled set, mask subset for the w-vs-maskwhite comparison
P = np.isin(sp, POW) | hn
Pm = P & hasm


def center(v, msk):
    c = np.full(len(v), np.nan)
    for t in set(sp[msk]):
        k = msk & (sp == t)
        c[k] = v[k] - np.median(v[k & (y == 0)])
    return c


t5 = {}
for name, v, msk in [
    ("w", s, P),
    ("bright", br, P),
    ("w_masked", s, Pm),
    ("bright_masked", br, Pm),
    ("maskwhite", mw, Pm),
]:
    t5[name] = {
        "raw": auc(v[msk], y[msk]),
        "centered": auc(center(v, msk)[msk], y[msk]),
    }
cw, cm, cb = center(s, Pm)[Pm], center(mw, Pm)[Pm], center(br, Pm)[Pm]
yp, spp = y[Pm], sp[Pm]
t5["primary_d_w_minus_mw_ci"] = boot_diff(cw, cm, yp, strata=spp)
t5["d_w_minus_bright_ci"] = boot_diff(cw, cb, yp, strata=spp)


def loso(X):
    X = (X - X.mean(0)) / X.std(0)
    p = np.zeros(len(yp))
    for t in np.unique(spp):
        te = spp == t
        p[te] = LogisticRegression().fit(X[~te], yp[~te]).decision_function(X[te])
    return auc(p, yp)


t5["loso_mw"] = loso(cm[:, None])
t5["loso_mw_w"] = loso(np.c_[cm, cw])
t5["loso_mw_bright"] = loso(np.c_[cm, cb])
lo, hi = t5["primary_d_w_minus_mw_ci"]
gain = t5["loso_mw_w"] - t5["loso_mw"]
t5["verdict"] = (
    "ADDS"
    if (lo > 0 and gain >= 0.02)
    else "DOES NOT ADD"
    if (hi < 0.02 and gain < 0.02)
    else "INCONCLUSIVE"
)
R["t5"] = t5
print("T5", json.dumps(t5, indent=0))
json.dump(R, open("results.json", "w"), indent=1)
# contact sheet: top 8 by w per transfer species (green border = labeled white form, red = normal)
T = 150
K = 8
sheet = Image.new("RGB", (K * T + 150, len(TR) * T), "white")
d = ImageDraw.Draw(sheet)
for r_, t in enumerate(TR):
    k = np.flatnonzero(sp == t)
    top = k[np.argsort(-s[k])[:K]]
    d.text((4, r_ * T + 60), t, fill="black")
    for c_, i in enumerate(top):
        im = Image.open(f"images/{man[i]['photo_id']}.jpg").convert("RGB")
        im.thumbnail((T - 8, T - 8))
        bg = Image.new("RGB", (T, T), (40, 160, 60) if y[i] else (200, 40, 40))
        bg.paste(im, (4, 4))
        sheet.paste(bg, (150 + c_ * T, r_ * T))
sheet.save("contact_top_w.jpg", quality=85)
print("sheet saved")
