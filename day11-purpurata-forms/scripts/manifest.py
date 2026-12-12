"""Pick photos to download: every C. purpurata row with any form label, plus up to 120 single-label
C. intermedia rows per form (species control + descriptive intermedia forms; random, seed 0). Usage: python3 scripts/manifest.py data/labels.csv data/manifest.csv"""

import csv
import random
import sys

rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["url"]]
pur = [
    r
    for r in rows
    if r["species"] == "purpurata" and (r["lipcolor"] or r["petal"] or r["lippattern"])
]
inter = [r for r in rows if r["species"] == "intermedia" and r["lipcolor"] and "|" not in r["lipcolor"]]
random.Random(0).shuffle(inter)
cap = {}
inter = [r for r in inter if cap.setdefault(r["lipcolor"], []).append(1) or len(cap[r["lipcolor"]]) <= 120]
inter = sorted(inter, key=lambda r: r["id"])
random.Random(0).shuffle(pur)  # cap 10 photos per (owner, label combination): bursts of one plant add little
seen = {}
pur = [r for r in pur if seen.setdefault((r["owner"], r["lipcolor"], r["petal"], r["lippattern"]), []).append(1) or len(seen[(r["owner"], r["lipcolor"], r["petal"], r["lippattern"])]) <= 10]
out = sorted(pur, key=lambda r: r["id"]) + inter
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    [w.writerow(r) for r in out]
print(
    f"manifest: purpurata labeled {len(pur)}, intermedia {len(inter)} (of {sum(r['species'] == 'intermedia' for r in rows)})"
)
