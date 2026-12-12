"""U2b manifest: every labeled row (no download cap; the per-plant cap is applied at scoring, PREREG_U2b.md), U2 order
first so U2 embeddings are reused. Writes the full manifest and the rows still to download/embed.
Usage: python3 scripts/manifest_U2b.py data/labels_U2b.csv data/manifest.csv data/manifest_U2b.csv data/manifest_U2b_new.csv"""

import csv
import sys

rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["url"]]
u2 = [r["id"] for r in csv.DictReader(open(sys.argv[2]))]
AX = {"purpurata": ("lipcolor", "petal", "lippattern"), "intermedia": ("lipcolor", "icolor", "ipattern")}
lab = {r["id"]: r for r in rows if any(r[a] for a in AX[r["species"]])}
miss = [i for i in u2 if i not in lab]
assert not miss, f"U2 rows lost under U2b rules: {len(miss)} {miss[:5]}"
order = u2 + sorted(i for i in lab if i not in set(u2))
with open(sys.argv[3], "w", newline="") as f, open(sys.argv[4], "w", newline="") as g:
    w, w2 = csv.DictWriter(f, fieldnames=list(rows[0]) + ["in_u2"]), csv.DictWriter(g, fieldnames=list(rows[0]) + ["in_u2"])
    w.writeheader(); w2.writeheader()
    U = set(u2)
    for i in order:
        r = dict(lab[i], in_u2=int(i in U))
        w.writerow(r)
        if i not in U:
            w2.writerow(r)
print(f"manifest_U2b {len(order)} rows (U2 {len(u2)}, new {len(order) - len(u2)})")
