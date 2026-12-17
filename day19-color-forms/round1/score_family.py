"""Family color-form test (PREREG.md): per-species Day 11 recipe (OrchidCLIP vs color histogram) and the shared-name
leave-one-species-out model, scored on AOS form-award photos.
Inputs: transfer manifest + emb_transfer.npz, labels.csv (titles); data/manifest_concolor.csv, data/manifest_aos.csv,
data/emb_family.npz; data/aos/records.tsv. Outputs: results/<mode>.json, results/preds_<mode>.csv.
Usage: python score_family.py planted | null | real   (real refuses to run unless PREREG.md matches PREREG.sha256)"""

import collections
import csv
import hashlib
import json
import os
import re
import sys

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
TD = "/home/mjarnold/advent-work/purpurata-forms/transfer/data"
MODE = sys.argv[1]
assert MODE in ("planted", "null", "real"), MODE
if MODE == "real":
    h = hashlib.sha256(open(f"{HERE}/PREREG.md", "rb").read()).hexdigest()
    assert h == open(f"{HERE}/PREREG.sha256").read().split()[0], (
        "PREREG.md changed since it was frozen"
    )
CS, NBOOT, MIN_PLANTS, MIN_PHOTOS, MIN_OWNERS, DHASH_MAX = (
    (0.001, 0.01, 0.1, 1.0),
    2000,
    5,
    30,
    8,
    6,
)
SHARED = ["alba", "semialba", "coerulea", "concolor", "flammea", "rubra", "typical"]
rng0 = np.random.default_rng(0)


# ---- training photos: transfer manifest + concolor, with their embeddings
def emb(path):
    # read each array once: indexing an NpzFile re-reads the whole array, and every row view keeps that copy alive
    with np.load(path, allow_pickle=True) as z:
        e = {k: z[k] for k in z.files}
    return {str(i): k for k, i in enumerate(e["id"])}, e


tr_rows = [r for r in csv.DictReader(open(f"{TD}/manifest.csv"))]
tr_rows += [r for r in csv.DictReader(open(f"{HERE}/data/manifest_concolor.csv"))]
ix_t, ET = emb(f"{TD}/emb_transfer.npz")
ix_f, EF = emb(f"{HERE}/data/emb_family.npz")


def feats(ids, key):
    out = []
    for i in ids:
        if i in ix_t:
            assert ET["ok"][ix_t[i]], i
            out.append(ET[key][ix_t[i]])
        else:
            assert EF["ok"][ix_f[i]], i
            out.append(EF[key][ix_f[i]])
    return np.array(out)


tr_rows = [
    r
    for r in tr_rows
    if (r["id"] in ix_t and ET["ok"][ix_t[r["id"]]])
    or (r["id"] in ix_f and EF["ok"][ix_f[r["id"]]])
]
for r in tr_rows:
    r["label"] = "typical" if r["form"] in ("plain", "tipo") else r["form"]
title = {r["id"]: r["title"] for r in csv.DictReader(open(f"{TD}/labels.csv"))}

# ---- AOS test photos: epithet -> class, plants, leakage drops
FORMW = re.compile(
    r"\b(alba|semi-?alba|coerulea|caerulea|concolor|rubra|flammea|flamea|suave|tipo|typica|vinicolor|striata|aquinii|amesiana|werkhauser\w*|delicata|carnea|perola|indigo)\b",
    re.IGNORECASE,
)
CMAP = {
    "alba": "alba",
    "semi-alba": "semialba",
    "semialba": "semialba",
    "coerulea": "coerulea",
    "caerulea": "coerulea",
    "concolor": "concolor",
    "flamea": "flammea",
    "flammea": "flammea",
    "rubra": "rubra",
}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("’", "'")).strip()


te = []
aos_ids = {
    r["image"]: r["id"] for r in csv.DictReader(open(f"{HERE}/data/manifest_aos.csv"))
}
for r in csv.DictReader(open(f"{HERE}/data/aos/records.tsv"), delimiter="\t"):
    words = [w.lower() for w in FORMW.findall(r["Epithet"])]
    cls = {CMAP.get(w) for w in words}
    if len(cls) != 1 or None in cls:
        continue  # two classes, or another form word
    cv = norm(r["CultivarName"])
    plant = f"{r['species']}|{cv}" if cv else f"{r['species']}|award{r['AwardID']}"
    for im in filter(None, r["images"].split(";")):
        te.append(
            dict(
                id=aos_ids[im],
                species=r["species"],
                label=next(iter(cls)),
                plant=plant,
                cultivar=cv,
                award=r["AwardID"],
            )
        )
assert te, "no test photos"
n_unreadable = sum(not EF["ok"][ix_f[t["id"]]] for t in te)
te = [t for t in te if EF["ok"][ix_f[t["id"]]]]


# dHash near-duplicates of any training photo (fail safe: every match dropped)
def bits(a):
    return np.unpackbits(np.asarray(a, np.uint8), axis=1).astype(bool)


Btr = bits(feats([r["id"] for r in tr_rows], "dhash"))
Bte = bits(feats([t["id"] for t in te], "dhash"))
dmin = np.array([(Btr != b).sum(1).min() for b in Bte])
# cultivar names that appear in a same-species training title
sp_titles = collections.defaultdict(list)
for r in tr_rows:
    sp_titles[r["species"]].append(
        norm(title.get(r.get("flickr_id", r["id"].split("/")[-1]), ""))
    )
drop = collections.Counter()
keep = []
for t, d in zip(te, dmin):
    if d <= DHASH_MAX:
        drop["dhash"] += 1
        continue
    if (
        t["cultivar"]
        and len(t["cultivar"]) >= 3
        and any(t["cultivar"] in s for s in sp_titles[t["species"]])
    ):
        drop["cultivar"] += 1
        continue
    keep.append(t)
te = keep


# ---- units
def train_bar(rows):
    n, own = collections.Counter(), collections.defaultdict(set)
    for r in rows:
        n[r["label"]] += 1
        own[r["label"]].add(r["owner"])
    return sorted(k for k in n if n[k] >= MIN_PHOTOS and len(own[k]) >= MIN_OWNERS)


units = {}
for sp in sorted({t["species"] for t in te}):
    rows = [r for r in tr_rows if r["species"] == sp]
    tcl = train_bar(rows)
    plants = collections.defaultdict(set)
    for t in te:
        if t["species"] == sp:
            plants[t["label"]].add(t["plant"])
    test_cl = sorted(k for k in plants if len(plants[k]) >= MIN_PLANTS and k in tcl)
    if len(test_cl) >= 2:
        units[sp] = dict(train_classes=tcl, test_classes=test_cl)


# ---- model (Day 11 recipe)
def fit(X, y, g):
    sc = StandardScaler().fit(X)
    Z = sc.transform(X)
    pca = PCA(min(128, X.shape[1], len(y) // 2), random_state=0).fit(Z)
    Z = pca.transform(Z)
    best, c = -1, None
    for cand in CS:
        s = []
        for a, b in StratifiedGroupKFold(3, shuffle=True, random_state=0).split(
            Z, y, g
        ):
            p = (
                LogisticRegression(C=cand, class_weight="balanced", max_iter=3000)
                .fit(Z[a], y[a])
                .predict(Z[b])
            )
            s.append(np.mean([np.mean(p[y[b] == k] == k) for k in np.unique(y[b])]))
        if np.mean(s) > best:
            best, c = np.mean(s), cand
    m = LogisticRegression(C=c, class_weight="balanced", max_iter=3000).fit(Z, y)
    return lambda Xt: m.predict(pca.transform(sc.transform(Xt)))


def ba(y, p, classes):
    return float(np.mean([np.mean(p[y == k] == k) for k in classes]))


def test_X(sp_te, sp_tr, key):
    """Test features; 'planted' swaps each for a random training photo of its class in that species."""
    if MODE != "planted":
        return feats([t["id"] for t in sp_te], key)
    pool = collections.defaultdict(list)
    for r in sp_tr:
        pool[r["label"]].append(r["id"])
    rr = np.random.default_rng(1)
    return feats(
        [pool[t["label"]][rr.integers(len(pool[t["label"]]))] for t in sp_te], key
    )


def labels(rows, seed):
    y = np.array([r["label"] for r in rows])
    if MODE == "null":
        y = np.random.default_rng(seed).permutation(y)
    return y


out = dict(
    mode=MODE,
    drops=dict(drop, unreadable=n_unreadable),
    n_test_photos=len(te),
    units={},
    shared={},
)
pred_rows = []
per = {}  # species -> dict(y, plant, p_clip, p_hist, p_loso)
for si, (sp, u) in enumerate(units.items()):
    rows = [
        r for r in tr_rows if r["species"] == sp and r["label"] in u["train_classes"]
    ]
    sp_te = [t for t in te if t["species"] == sp and t["label"] in u["test_classes"]]
    y, g = labels(rows, si), np.array([r["owner"] for r in rows])
    yt = np.array([t["label"] for t in sp_te])
    plant = np.array([t["plant"] for t in sp_te])
    d = dict(y=yt, plant=plant)
    for key, name in (("orchidclip", "clip"), ("hist_global", "hist")):
        f = fit(feats([r["id"] for r in rows], key), y, g)
        d[name] = f(test_X(sp_te, rows, key))
    per[sp] = d
    out["units"][sp] = dict(
        u,
        n_photos=len(sp_te),
        n_plants=len(set(plant)),
        plants_per_class={k: len(set(plant[yt == k])) for k in u["test_classes"]},
        ba_clip=ba(yt, d["clip"], u["test_classes"]),
        ba_hist=ba(yt, d["hist"], u["test_classes"]),
        guess=1 / len(u["train_classes"]),
    )

# ---- shared names, leave one species out
sh_rows = [
    r
    for r in tr_rows
    if r["species"].split()[0] in ("Cattleya", "Phalaenopsis") and r["label"] in SHARED
]
sh_classes = [k for k in train_bar(sh_rows) if k in SHARED]
sh_rows = [r for r in sh_rows if r["label"] in sh_classes]
out["shared"]["classes"] = sh_classes
for si, (sp, u) in enumerate(units.items()):
    rows = [r for r in sh_rows if r["species"] != sp]
    sp_te = [t for t in te if t["species"] == sp and t["label"] in u["test_classes"]]
    y, g = labels(rows, 100 + si), np.array([r["owner"] for r in rows])
    f = fit(feats([r["id"] for r in rows], "orchidclip"), y, g)
    sp_tr = [r for r in tr_rows if r["species"] == sp]
    per[sp]["loso"] = f(test_X(sp_te, sp_tr, "orchidclip"))
    tc = [k for k in u["test_classes"] if k in sh_classes]
    out["units"][sp]["ba_loso"] = ba(per[sp]["y"], per[sp]["loso"], tc) if tc else None
    out["units"][sp]["loso_classes"] = tc


# ---- pooled statistics, plants resampled within species
def stat(d_by_sp, fn):
    return float(
        np.mean([fn(sp, d, np.arange(len(d["y"]))) for sp, d in d_by_sp.items()])
    )


def boot(fn):
    vals = []
    mem = {
        sp: {p: np.where(d["plant"] == p)[0] for p in np.unique(d["plant"])}
        for sp, d in per.items()
    }
    rng = np.random.default_rng(1)
    for _ in range(NBOOT):
        v = []
        for sp, d in per.items():
            ps = list(mem[sp])
            pick = rng.choice(len(ps), len(ps))
            i = np.concatenate([mem[sp][ps[j]] for j in pick])
            v.append(fn(sp, d, i))
        vals.append(np.nanmean(v))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def rec(y, p, classes):
    r = [np.mean(p[y == k] == k) for k in classes if np.any(y == k)]
    return np.mean(r) if r else np.nan


diff = lambda sp, d, i: (
    rec(d["y"][i], d["clip"][i], units[sp]["test_classes"])
    - rec(d["y"][i], d["hist"][i], units[sp]["test_classes"])
)
loso = lambda sp, d, i: (
    rec(d["y"][i], d["loso"][i], out["units"][sp]["loso_classes"])
    if out["units"][sp]["loso_classes"]
    else np.nan
)
eff, eff_ci = stat(per, diff), boot(diff)
ls, ls_ci = (
    float(np.nanmean([loso(sp, d, np.arange(len(d["y"]))) for sp, d in per.items()])),
    boot(loso),
)
guess_sh = 1 / len(sh_classes)
out["per_species"] = dict(
    n_species=len(units),
    effect=eff,
    ci=eff_ci,
    verdict="HOLDS" if eff_ci[0] > 0 else "DOES NOT HOLD",
    mean_ba_clip=float(np.mean([u["ba_clip"] for u in out["units"].values()])),
    mean_ba_hist=float(np.mean([u["ba_hist"] for u in out["units"].values()])),
)
out["shared"].update(
    mean_ba_loso=ls,
    ci=ls_ci,
    guess=guess_sh,
    verdict="SHARED" if ls_ci[0] > guess_sh else "NOT SHARED",
)
os.makedirs(f"{HERE}/results", exist_ok=True)
json.dump(out, open(f"{HERE}/results/{MODE}.json", "w"), indent=1)
with open(f"{HERE}/results/preds_{MODE}.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["species", "id", "plant", "recorded", "clip", "hist", "loso"])
    for sp, d in per.items():
        ids = [
            t["id"]
            for t in te
            if t["species"] == sp and t["label"] in units[sp]["test_classes"]
        ]
        for k in range(len(d["y"])):
            w.writerow(
                [
                    sp,
                    ids[k],
                    d["plant"][k],
                    d["y"][k],
                    d["clip"][k],
                    d["hist"][k],
                    d["loso"][k],
                ]
            )
print(
    json.dumps(
        {k: out[k] for k in ("drops", "n_test_photos", "per_species", "shared")},
        indent=1,
    )
)
for sp, u in out["units"].items():
    print(
        f"{sp:28s} {u['n_plants']:3d} plants {u['test_classes']} clip {u['ba_clip']:.2f} hist {u['ba_hist']:.2f} loso {u['ba_loso']}"
    )
