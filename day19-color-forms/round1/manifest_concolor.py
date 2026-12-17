"""Concolor training photos (missing from the transfer manifest): every concolor-labeled Flickr photo in
transfer/data/labels.csv, at most 10 per photographer per species (seed 0, as manifest_transfer.py).
Writes data/manifest_concolor.csv (id = family/<flickr id>, for scripts/download.py)."""
import csv, random, collections
L = [r for r in csv.DictReader(open("/home/mjarnold/advent-work/purpurata-forms/transfer/data/labels.csv")) if r["form"] == "concolor"]
by = collections.defaultdict(list)
for r in L: by[(r["species"], r["owner"])].append(r)
rng = random.Random(0); keep = []
for k in sorted(by):
    rs = sorted(by[k], key=lambda r: r["id"]); rng.shuffle(rs); keep += rs[:10]
with open("data/manifest_concolor.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "flickr_id", "species", "form", "owner", "license", "url"])
    for r in keep: w.writerow([f"family/{r['id']}", r["id"], r["species"], "concolor", r["owner"], r["license"], r["url"]])
print(len(L), "concolor labels ->", len(keep), "kept;", collections.Counter(r["species"] for r in keep).most_common(8))
