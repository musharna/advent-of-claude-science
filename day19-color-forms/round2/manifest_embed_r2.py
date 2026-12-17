"""Photo lists for embedding: data/manifest_aos.csv (one row per AOS image in data/aos/records.tsv) and
data/manifest_embed.csv (new Flickr training photos + AOS images; ids relative to /mnt/c/advent-bulk/purpurata,
the embedder's photo folder). Run after crawl_r2.py and download.py finish."""

import csv
import os

IMG = "/mnt/c/advent-bulk/color-forms/aos_r2"
BULK = "/mnt/c/advent-bulk/purpurata"
aos = []
for r in csv.DictReader(open("data/aos/records.tsv"), delimiter="\t"):
    assert os.path.exists(f"{IMG}/{r['image']}"), r["image"]
    aos.append(
        dict(
            image=r["image"],
            id=f"../color-forms/aos_r2/{r['image'][:-4]}",
            species=r["species"],
        )
    )
with open("data/manifest_aos.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["image", "id", "species"])
    w.writeheader()
    w.writerows(aos)
new = [r["id"] for r in csv.DictReader(open("data/manifest_download.csv"))]
missing = [i for i in new if not os.path.exists(f"{BULK}/{i}.jpg")]
with open("data/manifest_embed.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id"])
    for i in [i for i in new if i not in set(missing)] + [a["id"] for a in aos]:
        w.writerow([i])
print(
    len(aos),
    "AOS images;",
    len(new) - len(missing),
    "Flickr photos;",
    len(missing),
    "Flickr photos not on disk",
)
