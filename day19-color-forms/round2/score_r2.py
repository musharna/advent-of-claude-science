"""Round-2 color-form test (PREREG_r2.md): per-species Day 11 recipe (OrchidCLIP vs color histogram) on named forms
(test 1) and on named form vs typical (test 2), and a shared-name leave-one-species-out model (test 3).
Inputs: data/manifest_r2.csv, data/aos/records.tsv, data/manifest_aos.csv, round-1 emb_transfer.npz, data/emb_r2_{0,1,2}.npz.
Outputs: results/<mode>.json, results/preds_<mode>.csv.
Usage: python score_r2.py planted | null | real   (real refuses to run unless PREREG_r2.sha256 matches)"""

import collections
import csv
import hashlib
import json
import os
import re
import sys
import time

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
MODE = sys.argv[1]
assert MODE in ("planted", "null", "real"), MODE
if MODE == "real":
    for line in open(f"{HERE}/PREREG_r2.sha256"):
        h, f = line.split()
        assert hashlib.sha256(open(f"{HERE}/{f}", "rb").read()).hexdigest() == h, (
            f"{f} changed since it was frozen"
        )
CS, NBOOT, MIN_PLANTS, MIN_PHOTOS, MIN_OWNERS, DHASH_MAX = (
    (0.001, 0.01, 0.1, 1.0),
    2000,
    5,
    30,
    8,
    6,
)


def emb(path):  # each array read once (NpzFile indexing re-reads the whole array)
    with np.load(path, allow_pickle=True) as z:
        e = {k: z[k] for k in z.files}
    return {str(i): k for k, i in enumerate(e["id"])}, e


IX, EM = zip(
    emb("/home/mjarnold/advent-work/purpurata-forms/transfer/data/emb_transfer.npz"),
    *[emb(f"{HERE}/data/emb_r2_{j}.npz") for j in range(3)],  # embed_chunks.sh output
)


def where(i):
    for ix, e in zip(IX, EM):
        if i in ix and e["ok"][ix[i]]:
            return e, ix[i]
    return None


def feats(ids, key):
    out = []
    for i in ids:
        w = where(i)
        assert w is not None, f"no embedding for {i}"
        out.append(w[0][key][w[1]])
    return np.array(out)


tr_rows = list(csv.DictReader(open(f"{HERE}/data/manifest_r2.csv")))
n_tr_unread = sum(where(r["id"]) is None for r in tr_rows)
tr_rows = [r for r in tr_rows if where(r["id"]) is not None]


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


img2id = {
    r["image"]: r["id"] for r in csv.DictReader(open(f"{HERE}/data/manifest_aos.csv"))
}
te = []
for r in csv.DictReader(open(f"{HERE}/data/aos/records.tsv"), delimiter="\t"):
    cv = norm(r["CultivarName"])
    te.append(
        dict(
            id=img2id[r["image"]],
            species=r["species"],
            label=r["label"],
            cultivar=cv,
            plant=f"{r['species']}|{cv}"
            if cv
            else f"{r['species']}|award{r['AwardID']}",
        )
    )
n_te_unread = sum(where(t["id"]) is None for t in te)
te = [t for t in te if where(t["id"]) is not None]

# leakage: dHash near-duplicates of any training photo; cultivar names in same-species training titles
bits = lambda a: np.unpackbits(np.asarray(a, np.uint8), axis=1).astype(bool)
Btr = bits(feats([r["id"] for r in tr_rows], "dhash"))
dmin = np.array(
    [(Btr != b).sum(1).min() for b in bits(feats([t["id"] for t in te], "dhash"))]
)
titles = collections.defaultdict(list)
for r in tr_rows:
    titles[r["species"]].append(norm(r["title"]))
drop, keep = collections.Counter(), []
for t, d in zip(te, dmin):
    if d <= DHASH_MAX:
        drop["dhash"] += 1
    elif (
        t["cultivar"]
        and len(t["cultivar"]) >= 3
        and any(t["cultivar"] in s for s in titles[t["species"]])
    ):
        drop["cultivar"] += 1
    else:
        keep.append(t)
te = keep
print(f"{time.strftime('%H:%M:%S')} leakage done: {len(te)} test photos", flush=True)

# units
trn = collections.defaultdict(
    lambda: collections.defaultdict(set)
)  # sp -> label -> owners
cnt = collections.defaultdict(collections.Counter)
for r in tr_rows:
    trn[r["species"]][r["label"]].add(r["owner"])
    cnt[r["species"]][r["label"]] += 1
train_classes = {
    sp: sorted(
        k for k in cnt[sp] if cnt[sp][k] >= MIN_PHOTOS and len(trn[sp][k]) >= MIN_OWNERS
    )
    for sp in cnt
}
plants = collections.defaultdict(lambda: collections.defaultdict(set))
for t in te:
    plants[t["species"]][t["label"]].add(t["plant"])
enter = {}
for sp in sorted(plants):
    k = [
        c
        for c in sorted(plants[sp])
        if len(plants[sp][c]) >= MIN_PLANTS and c in train_classes.get(sp, [])
    ]
    if len(k) >= 2:
        enter[sp] = k
T1 = {
    sp: [c for c in k if c != "typical"]
    for sp, k in enter.items()
    if len([c for c in k if c != "typical"]) >= 2
}
T2 = {sp: k for sp, k in enter.items() if "typical" in k}
print(
    f"{time.strftime('%H:%M:%S')} units: {len(enter)} species enter, T1 {len(T1)}, T2 {len(T2)}",
    flush=True,
)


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


def test_X(sp_te, sp_tr, key):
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
    return np.random.default_rng(seed).permutation(y) if MODE == "null" else y


def rec(y, p, classes):
    r = [np.mean(p[y == k] == k) for k in classes if np.any(y == k)]
    return np.mean(r) if r else np.nan


# per-species models (one fit per species serves tests 1 and 2)
per = {}
for si, sp in enumerate(sorted(enter)):
    rows = [
        r for r in tr_rows if r["species"] == sp and r["label"] in train_classes[sp]
    ]
    sp_te = [t for t in te if t["species"] == sp and t["label"] in enter[sp]]
    y, g = labels(rows, si), np.array([r["owner"] for r in rows])
    d = dict(
        y=np.array([t["label"] for t in sp_te]),
        plant=np.array([t["plant"] for t in sp_te]),
        ids=[t["id"] for t in sp_te],
    )
    for key, name in (("orchidclip", "clip"), ("hist_global", "hist")):
        d[name] = fit(feats([r["id"] for r in rows], key), y, g)(
            test_X(sp_te, rows, key)
        )
    per[sp] = d
    print(f"{time.strftime('%H:%M:%S')} per-species {sp}", flush=True)

# shared model, leave one species out
sh_rows = [r for r in tr_rows if r["label"] in train_classes.get(r["species"], [])]
o, n = collections.defaultdict(set), collections.Counter()
for r in sh_rows:
    o[r["label"]].add(r["owner"])
    n[r["label"]] += 1
sh_classes = sorted(k for k in n if n[k] >= MIN_PHOTOS and len(o[k]) >= MIN_OWNERS)
sh_rows = [r for r in sh_rows if r["label"] in sh_classes]
X_sh = feats([r["id"] for r in sh_rows], "orchidclip")
sp_sh = np.array([r["species"] for r in sh_rows])


def fit_predict(X, y, g, Xte):
    return fit(X, y, g)(Xte)


# inputs built in the main process with the same row order and seeds as a serial loop; workers get plain arrays
tasks = []
for si, sp in enumerate(sorted(per)):
    keep_ix = np.where(sp_sh != sp)[0]
    rows = [sh_rows[i] for i in keep_ix]
    sp_te = [t for t in te if t["species"] == sp and t["label"] in enter[sp]]
    Xte = test_X(sp_te, [r for r in tr_rows if r["species"] == sp], "orchidclip")
    tasks.append((keep_ix, labels(rows, 100 + si), np.array([r["owner"] for r in rows]), Xte))

from joblib import Parallel, delayed

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "2"
preds = Parallel(n_jobs=6, backend="loky", verbose=5)(
    delayed(fit_predict)(X_sh[k], y, g, Xte) for k, y, g, Xte in tasks
)
for sp, p in zip(sorted(per), preds):
    per[sp]["loso"] = p
print(f"{time.strftime('%H:%M:%S')} loso done ({len(preds)} species)", flush=True)


def boot(units, fn):
    mem = {
        sp: {p: np.where(per[sp]["plant"] == p)[0] for p in np.unique(per[sp]["plant"])}
        for sp in units
    }
    rng, vals = np.random.default_rng(1), []
    for _ in range(NBOOT):
        v = []
        for sp in units:
            ps = list(mem[sp])
            i = np.concatenate([mem[sp][ps[j]] for j in rng.choice(len(ps), len(ps))])
            v.append(fn(sp, i))
        vals.append(np.nanmean(v))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def effect(units):
    fn = lambda sp, i: (
        rec(per[sp]["y"][i], per[sp]["clip"][i], units[sp])
        - rec(per[sp]["y"][i], per[sp]["hist"][i], units[sp])
    )
    allp = lambda sp: np.arange(len(per[sp]["y"]))
    e = float(np.nanmean([fn(sp, allp(sp)) for sp in units]))
    ci = boot(units, fn) if units else [np.nan, np.nan]
    return dict(
        n_species=len(units),
        effect=e,
        ci=ci,
        verdict="HOLDS" if ci[0] > 0 else "DOES NOT HOLD",
        species={
            sp: dict(
                classes=units[sp],
                plants={c: len(plants[sp][c]) for c in units[sp]},
                ba_clip=float(rec(per[sp]["y"], per[sp]["clip"], units[sp])),
                ba_hist=float(rec(per[sp]["y"], per[sp]["hist"], units[sp])),
                guess=1 / len(train_classes[sp]),
            )
            for sp in units
        },
    )


L = {sp: [c for c in enter[sp] if c in sh_classes] for sp in per}
L = {sp: k for sp, k in L.items() if k}
lfn = lambda sp, i: rec(per[sp]["y"][i], per[sp]["loso"][i], L[sp])
ls = float(np.nanmean([lfn(sp, np.arange(len(per[sp]["y"]))) for sp in L]))
lci = boot(L, lfn)
guess = 1 / len(sh_classes)
out = dict(
    mode=MODE,
    drops=dict(drop, unreadable_test=n_te_unread, unreadable_train=n_tr_unread),
    n_test_photos=len(te),
    test1_named=effect(T1),
    test2_typical=effect(T2),
    test3_shared=dict(
        classes=sh_classes,
        guess=guess,
        mean_ba_loso=ls,
        ci=lci,
        verdict="SHARED" if lci[0] > guess else "NOT SHARED",
        species={sp: float(lfn(sp, np.arange(len(per[sp]["y"])))) for sp in L},
    ),
)
os.makedirs(f"{HERE}/results", exist_ok=True)
json.dump(out, open(f"{HERE}/results/{MODE}.json", "w"), indent=1)
with open(f"{HERE}/results/preds_{MODE}.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["species", "id", "plant", "recorded", "clip", "hist", "loso"])
    for sp, d in per.items():
        for k in range(len(d["y"])):
            w.writerow(
                [
                    sp,
                    d["ids"][k],
                    d["plant"][k],
                    d["y"][k],
                    d["clip"][k],
                    d["hist"][k],
                    d["loso"][k],
                ]
            )
for t in ("test1_named", "test2_typical"):
    x = out[t]
    print(
        t,
        x["n_species"],
        "species, effect",
        round(x["effect"], 3),
        [round(v, 3) for v in x["ci"]],
        x["verdict"],
    )
    for sp, u in x["species"].items():
        print(
            f"   {sp:30s} {u['plants']} clip {u['ba_clip']:.2f} hist {u['ba_hist']:.2f}"
        )
x = out["test3_shared"]
print(
    "test3_shared",
    len(L),
    "species, LOSO",
    round(ls, 3),
    [round(v, 3) for v in lci],
    "guess",
    round(guess, 3),
    x["verdict"],
    x["classes"],
)
print("drops", out["drops"], "test photos", len(te))
