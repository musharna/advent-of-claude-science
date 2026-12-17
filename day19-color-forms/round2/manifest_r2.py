"""Round-2 training manifest from data/labels.csv (label_r2.py on round-1 + round-2 Flickr metadata): plain + tipo =
typical; <= 10 photos per photographer per (species, label); typical <= 200 per species (seed 0); only labels that
meet the training bar (>= 30 photos, >= 8 photographers) after capping. Photos already embedded in round 1 keep their
id (transfer/<flickr id>); the rest get r2/<flickr id> and are listed in data/manifest_download.csv."""

import collections
import csv
import random

import numpy as np

EMB1 = "/home/mjarnold/advent-work/purpurata-forms/transfer/data/emb_transfer.npz"
rows = list(csv.DictReader(open("data/labels.csv")))
for r in rows:
    r["label"] = "typical" if r["form"] in ("plain", "tipo") else r["form"]
rng = random.Random(0)


def owner_cap(rs, k=10):
    by = collections.defaultdict(list)
    for r in sorted(rs, key=lambda r: r["id"]):
        by[r["owner"]].append(r)
    out = []
    for o in sorted(by):
        g = by[o]
        rng.shuffle(g)
        out += g[:k]
    return out


e = np.load(EMB1, allow_pickle=True)
old = {str(i).split("/")[-1] for i, ok in zip(e["id"], e["ok"]) if ok}
keep, bar = [], collections.Counter()
for sp in sorted({r["species"] for r in rows}):
    R = [r for r in rows if r["species"] == sp]
    for lab in sorted({r["label"] for r in R}):
        g = owner_cap([r for r in R if r["label"] == lab])
        if lab == "typical":
            rng.shuffle(g)
            g = sorted(g[:200], key=lambda r: r["id"])
        if len(g) >= 30 and len({r["owner"] for r in g}) >= 8:
            keep += g
            bar[(sp, lab)] = len(g)
# a species can only enter a test with >= 2 training classes; drop the rest (writes data/species_enter.txt)
n_cls = collections.Counter(sp for sp, _ in bar)
keep = [r for r in keep if n_cls[r["species"]] >= 2]
bar = collections.Counter({k: v for k, v in bar.items() if n_cls[k[0]] >= 2})
open("data/species_enter.txt", "w").write(
    "\n".join(sorted(n_cls_sp for n_cls_sp in n_cls if n_cls[n_cls_sp] >= 2)) + "\n"
)
cols = [
    "id",
    "flickr_id",
    "species",
    "form",
    "label",
    "owner",
    "license",
    "url",
    "title",
]
with (
    open("data/manifest_r2.csv", "w", newline="") as fh,
    open("data/manifest_download.csv", "w", newline="") as fd,
):
    w, wd = csv.writer(fh), csv.writer(fd)
    w.writerow(cols)
    wd.writerow(["id", "flickr_id", "species", "form", "owner", "license", "url"])
    n_new = 0
    for r in keep:
        pid = f"transfer/{r['id']}" if r["id"] in old else f"r2/{r['id']}"
        w.writerow(
            [
                pid,
                r["id"],
                r["species"],
                r["form"],
                r["label"],
                r["owner"],
                r["license"],
                r["url"],
                r["title"],
            ]
        )
        if pid.startswith("r2/"):
            wd.writerow(
                [
                    pid,
                    r["id"],
                    r["species"],
                    r["form"],
                    r["owner"],
                    r["license"],
                    r["url"],
                ]
            )
            n_new += 1
print(
    len(keep),
    "training photos;",
    n_new,
    "to download;",
    len(bar),
    "(species, label) pass the bar",
)
by = collections.defaultdict(dict)
for (sp, lab), n in bar.items():
    by[sp][lab] = n
for sp in sorted(by):
    print(f"  {sp:30s} {by[sp]}")
