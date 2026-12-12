"""Confirmation manifest: hash every new photo (U2 dHash + pHash, scripts/hash_flickr.py functions), compare to all
Flickr photos in the bulk dir and to each other, match clone names to U2b Flickr cultivar keys, write
data/confirm/manifest.tsv and print the per-form counts. No model is run.
Near-duplicate = dHash Hamming <= 6 (U2 rule) or pHash Hamming <= 8; exact = dHash 0 and pHash <= 2.
in_confirm = image present, label_status ok, no Flickr or earlier within-set duplicate, clone not in Flickr.
Usage: python3 scripts/manifest_confirm.py"""

import collections
import csv
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/scripts")
from hash_flickr import dhash, load, phash

DN, PN, PX = 6, 8, 2
L = list(csv.DictReader(open(f"{ROOT}/data/confirm/labels.tsv"), delimiter="\t"))
cache_fn = f"{ROOT}/data/confirm/new_hashes.npz"
C = (
    dict(np.load(cache_fn))
    if os.path.exists(cache_fn)
    else {
        "id": np.array([]),
        "dhash": np.zeros((0, 8), np.uint8),
        "phash": np.zeros((0, 8), np.uint8),
    }
)
have = {k: i for i, k in enumerate(C["id"])}
ids, D, P, bad = [], [], [], []
for r in L:
    if not r["path"]:
        continue
    if r["photo_id"] in have:
        i = have[r["photo_id"]]
        d, p = C["dhash"][i], C["phash"][i]
    else:
        try:
            im = load(r["path"])
        except Exception as e:
            bad.append((r["photo_id"], repr(e)[:80]))
            r["label_status"] = "unreadable_image"
            continue
        d, p = dhash(im), phash(im)
    ids.append(r["photo_id"])
    D.append(d)
    P.append(p)
ids, D, P = np.array(ids), np.stack(D), np.stack(P)
np.savez(cache_fn, id=ids, dhash=D, phash=P)
F = np.load(f"{ROOT}/data/confirm/flickr_hashes.npz")


def ham(a, b):
    return (
        np.unpackbits(a, axis=1)[:, None, :] != np.unpackbits(b, axis=1)[None, :, :]
    ).sum(-1)


dF, pF = ham(D, F["dhash"]), ham(P, F["phash"])
dW, pW = ham(D, D), ham(P, P)
pos = {k: i for i, k in enumerate(ids)}

# Flickr cultivar keys per species (U2b labels; same cultivar_keys() normalization as label_confirm.py)
fl = collections.defaultdict(lambda: collections.defaultdict(set))
for r in csv.DictReader(open(f"{ROOT}/data/labels_U2b.csv")):
    for k in filter(None, r["cultivar"].split("|")):
        fl[r["species"]][k].add(r["id"])

# visual QC (data/confirm/visual_qc.tsv): hash candidates judged distinct on contact sheets are kept; no-flower
# images are excluded. A hash candidate with no verdict counts as a duplicate (fail safe).
QC = collections.defaultdict(dict)
for q in csv.DictReader(open(f"{ROOT}/data/confirm/visual_qc.tsv"), delimiter="\t"):
    QC[q["photo_id"]][q["check"]] = q["verdict"]
order = sorted(
    range(len(L)),
    key=lambda i: (
        L[i]["source"] != "smithsonian",
        L[i]["show_date"],
        L[i]["photo_id"],
    ),
)
kept_w = []
for i in order:
    r = L[i]
    r.update(
        dup_flag="", dup_with="", dup_dhash="", dup_phash="", flickr_clone_match=""
    )
    if r["photo_id"] in pos:
        j = pos[r["photo_id"]]
        near = np.where((dF[j] <= DN) | (pF[j] <= PN))[0]
        if len(near):
            b = near[np.argmin(dF[j][near] + pF[j][near])]
            exact = dF[j][b] == 0 and pF[j][b] <= PX
            r.update(
                dup_flag="flickr_exact" if exact else "flickr_near",
                dup_with=f"flickr:{F['id'][b]}",
                dup_dhash=int(dF[j][b]),
                dup_phash=int(pF[j][b]),
            )
        else:
            wn = [k for k in kept_w if dW[j, k] <= DN or pW[j, k] <= PN]
            if wn:
                k = min(wn, key=lambda k: dW[j, k] + pW[j, k])
                r.update(
                    dup_flag="within_near",
                    dup_with=ids[k],
                    dup_dhash=int(dW[j, k]),
                    dup_phash=int(pW[j, k]),
                )
            else:
                kept_w.append(j)
    hits = [k for k in filter(None, r["clone_key"].split("|")) if k in fl[r["taxon"]]]
    if hits:
        r["flickr_clone_match"] = ";".join(
            f"{k}:{len(fl[r['taxon']][k])}" for k in hits
        )
    r["dup_visual"] = QC[r["photo_id"]].get("hash_pair", "") if r["dup_flag"] else ""
    r["no_flower"] = int(QC[r["photo_id"]].get("flower_visible") == "no_flower")
    r["is_dup"] = int(bool(r["dup_flag"]) and r["dup_visual"] != "distinct")
    r["in_confirm"] = int(
        bool(r["path"])
        and r["label_status"] == "ok"
        and not r["is_dup"]
        and not r["no_flower"]
        and not r["flickr_clone_match"]
    )
    axes = (
        ("lipcolor", "petal", "lippattern")
        if r["taxon"] == "purpurata"
        else ("icolor", "ipattern")
    )
    r["form_label"] = ";".join(f"{a}={r[a]}" for a in axes if r[a])

OUT = [
    "path",
    "source",
    "taxon",
    "form_label",
    "lipcolor",
    "petal",
    "lippattern",
    "icolor",
    "ipattern",
    "cg_forms",
    "label_status",
    "in_confirm",
    "is_dup",
    "dup_flag",
    "dup_visual",
    "no_flower",
    "dup_with",
    "dup_dhash",
    "dup_phash",
    "flickr_clone_match",
    "raw_caption",
    "unmapped",
    "clone_raw",
    "clone_key",
    "exhibitor_or_accession",
    "city",
    "plant_id",
    "show",
    "show_date",
    "category_placing",
    "placing",
    "license",
    "photo_id",
    "url",
]
with open(f"{ROOT}/data/confirm/manifest.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=OUT, delimiter="\t", extrasaction="ignore")
    w.writeheader()
    w.writerows(L[i] for i in order)

print("unreadable:", bad)
print(
    "rows",
    len(L),
    "with image",
    sum(bool(r["path"]) for r in L),
    "in_confirm",
    sum(r["in_confirm"] for r in L),
)
print(
    "by source/taxon:",
    collections.Counter((r["source"], r["taxon"], bool(r["path"])) for r in L),
)
print(
    "label_status (with image):",
    collections.Counter((r["taxon"], r["label_status"]) for r in L if r["path"]),
)
print(
    "dup flags:",
    collections.Counter((r["source"], r["dup_flag"]) for r in L if r["path"]),
)
print(
    "clone matches:",
    [
        (r["photo_id"], r["clone_raw"], r["flickr_clone_match"])
        for r in L
        if r["flickr_clone_match"]
    ],
)
print(
    "dHash-only near (pHash > 8):",
    sum(
        1
        for r in L
        if r["dup_flag"] and r["dup_phash"] != "" and int(r["dup_phash"]) > PN
    ),
)
print(
    "pHash-only near (dHash > 6):",
    sum(
        1
        for r in L
        if r["dup_flag"] and r["dup_dhash"] != "" and int(r["dup_dhash"]) > DN
    ),
)
for sp, axes in (
    ("purpurata", ("lipcolor", "petal", "lippattern")),
    ("intermedia", ("icolor", "ipattern")),
):
    for ax in axes:
        ph, pl, ph_all, pl_all = (
            collections.Counter(),
            collections.defaultdict(set),
            collections.Counter(),
            collections.defaultdict(set),
        )
        for r in L:
            if r["taxon"] != sp or not r[ax] or "|" in r[ax] or not r["path"]:
                continue
            if r["in_confirm"]:
                ph[r[ax]] += 1
                pl[r[ax]].add(r["plant_id"])
            if r["label_status"] == "ok":
                ph_all[r[ax]] += 1
                pl_all[r[ax]].add(r["plant_id"])
        print(
            sp,
            ax,
            "in_confirm photos/plants:",
            ", ".join(f"{k} {n}/{len(pl[k])}" for k, n in ph.most_common()),
            "|| all ok-labeled:",
            ", ".join(f"{k} {n}/{len(pl_all[k])}" for k, n in ph_all.most_common()),
        )
