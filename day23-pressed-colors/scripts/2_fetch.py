"""Download one sheet and up to three living photos per pair. Pairs with a shared collector name come first.
Run: python 2_fetch.py MAX_PAIRS_PER_SPECIES SECONDS   In: found/   Out: pairs.json, img/"""

import json, glob, re, sys, time, os, io, urllib.request, collections, concurrent.futures as cf
from PIL import Image

Image.MAX_IMAGE_PIXELS = 5e8
cap, sec = int(sys.argv[1]), float(sys.argv[2])
t0 = time.time()
P = {}
for f in sorted(glob.glob("found/*.jsonl")):
    for l in open(f):
        try:
            r = json.loads(l)
            P[r["sheet"]] = r
        except ValueError:
            pass
os.makedirs("img", exist_ok=True)
used = set()
per = collections.Counter()
Q = []
for r in sorted(P.values(), key=lambda r: (-r["same_person"], r["sheet"])):
    if r["obs"] in used or per[r["species"]] >= cap or not r["sheet_img"]:
        continue
    used.add(r["obs"])
    per[r["species"]] += 1
    Q.append(r)
json.dump(Q, open("pairs.json", "w"))
print(
    "found",
    len(P),
    "kept",
    len(Q),
    "species",
    len(per),
    "same person",
    sum(r["same_person"] for r in Q),
)


def pic(u, f, size, big=False):
    if os.path.exists(f):
        return True
    if time.time() - t0 > sec:
        return None
    try:
        u = re.sub(
            r"(inaturalist-open-data\.s3\.amazonaws\.com/photos/\d+)/original\.", r"\1/large.", u
        )
        d = urllib.request.urlopen(
            urllib.request.Request(u, headers={"User-Agent": "photo-check/1.0"}), timeout=25
        ).read(80_000_000)
        i = Image.open(io.BytesIO(d))
        i.draft("RGB", (size, size))
        i = i.convert("RGB")
        i.thumbnail((size, size))
        i.save(f, quality=93)
        return True
    except Exception as e:
        return str(e)[:40]


def one(r):
    s = pic(r["sheet_img"][0][0], f"img/{r['sheet']}_s.jpg", 4200)
    if s is not True:
        return s, r["inst"]
    return [
        pic(u, f"img/{r['sheet']}_l{k}.jpg", 1400) for k, (u, _) in enumerate(r["live_img"][:3])
    ].count(True) > 0, r["inst"]


with cf.ThreadPoolExecutor(10) as ex:
    R = list(ex.map(one, Q))
print("ready", sum(x is True for x, _ in R), "not fetched yet", sum(x is None for x, _ in R))
print(
    "failures", collections.Counter((i, x) for x, i in R if x not in (True, None)).most_common(12)
)
print("sec", round(time.time() - t0))
