"""Pairs whose sheet and at least one living photo passed the picture check, with both colors.
Run: python 5_join.py   In: colors.json, pairs.json, ../picture_checks.csv   Out: pairs_rebuilt.csv"""

import csv
import json
import os

import numpy as np

CHECKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "picture_checks.csv")
colors = json.load(open("colors.json"))
pairs = {str(p["sheet"]): p for p in json.load(open("pairs.json"))}
kept = {r["picture"] for r in csv.DictReader(open(CHECKS)) if r["kept"] == "1"}

with open("pairs_rebuilt.csv", "w", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    names = "sheet observation species genus family herbarium date same_collector living_photos"
    out.writerow(names.split() + [f"{k}_{c}" for k in ("pressed", "living") for c in "Lab"])
    for sheet in sorted({p.split("_")[0] for p in kept}):
        photos = sorted(p for p in kept if p.startswith(sheet + "_l"))
        if sheet + "_s.jpg" not in kept or not photos:
            continue
        p = pairs[sheet]
        living = np.median([colors[x]["lab"] for x in photos], axis=0)
        row = [
            sheet,
            p["obs"],
            p["species"],
            p.get("genus") or p["species"].split()[0],
            p["family"],
        ]
        row += [p["inst"], p["date"], int(p["same_person"]), len(photos)]
        out.writerow(
            row + [round(float(v), 4) for v in (*colors[sheet + "_s.jpg"]["lab"], *living)]
        )
