"""Photo lists for embedding: data/manifest_aos.csv (one row per AOS award image in data/aos/records.tsv) and
data/manifest_embed.csv (concolor training photos + AOS images; ids relative to /mnt/c/advent-bulk/purpurata,
the embedder's photo folder). Run after crawl_aos_family.py finishes."""

import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "/mnt/c/advent-bulk/color-forms/aos"
aos = []
for r in csv.DictReader(open(f"{HERE}/data/aos/records.tsv"), delimiter="\t"):
    for im in filter(None, r["images"].split(";")):
        assert os.path.exists(f"{IMG}/{im}"), im
        aos.append(
            dict(
                image=im,
                id=f"../color-forms/aos/{im[:-4]}",
                species=r["species"],
                award=r["AwardID"],
            )
        )
with open(f"{HERE}/data/manifest_aos.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["image", "id", "species", "award"])
    w.writeheader()
    w.writerows(aos)
con = [r["id"] for r in csv.DictReader(open(f"{HERE}/data/manifest_concolor.csv"))]
with open(f"{HERE}/data/manifest_embed.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id"])
    for i in con + [a["id"] for a in aos]:
        w.writerow([i])
print(len(aos), "AOS images;", len(con), "concolor;", len(aos) + len(con), "to embed")
