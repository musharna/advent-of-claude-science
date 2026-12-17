"""Transfer-test photo list (PREREG_transfer.md): units (species, form) with >= 5 form photos from >= 2 owners and
>= 10 negatives (plain + tipo); <= 10 photos per owner per (species, class), negatives <= 200 per species, seed 0.
Usage: python3 transfer/manifest_transfer.py transfer/data/labels.csv transfer/data/manifest.csv"""

import collections
import csv
import random
import sys

TESTED = [
    "coerulea",
    "semialba",
    "alba",
    "rubra",
    "sanguinea",
    "carnea",
    "vinicolor",
    "suave",
    "flammea",
    "striata",
]
U2B = {r["id"] for r in csv.DictReader(open("data/manifest_U2b.csv"))}
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["id"] not in U2B]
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


keep, units = [], []
for sp in sorted({r["species"] for r in rows}):
    R = [r for r in rows if r["species"] == sp]
    neg = owner_cap([r for r in R if r["form"] in ("plain", "tipo")])
    rng.shuffle(neg)
    neg = sorted(neg[:200], key=lambda r: r["id"])
    sp_units = []
    for f in TESTED:
        pos = owner_cap([r for r in R if r["form"] == f])
        if len(pos) >= 5 and len({r["owner"] for r in pos}) >= 2 and len(neg) >= 10:
            sp_units.append(f)
            keep += pos
    if sp_units:
        keep += neg
        units += [(sp, f) for f in sp_units]
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "flickr_id", "species", "form", "owner", "license", "url"])
    for r in keep:
        w.writerow(
            [
                f"transfer/{r['id']}",
                r["id"],
                r["species"],
                r["form"],
                r["owner"],
                r["license"],
                r["url"],
            ]
        )
print(len(keep), "photos;", len(units), "units")
c = collections.Counter(f for _, f in units)
print("units per form:", dict(c))
for sp, f in units:
    print(" ", sp, f)
