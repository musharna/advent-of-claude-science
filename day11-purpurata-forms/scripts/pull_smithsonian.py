"""Smithsonian Gardens (OFEO-SG) C. purpurata / C. intermedia records + images via the SI Open Access API (CC0).
DEMO_KEY (no api.data.gov key in ~/.config). Raw API JSON cached in data/smithsonian/; images (screen size) to
/mnt/c/advent-bulk/purpurata/smithsonian/, 3 s apart. Usage: python3 scripts/pull_smithsonian.py"""

import csv
import json
import os
import re
import sys
import time
import urllib.parse

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{ROOT}/data/smithsonian"
IMG = "/mnt/c/advent-bulk/purpurata/smithsonian"
os.makedirs(OUT, exist_ok=True)
os.makedirs(IMG, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (compatible; orchid-research-client/1.0)"
KEY = os.environ.get("SI_KEY", "DEMO_KEY")
last = [0.0]


def get(url, **kw):
    w = 3.0 - (time.time() - last[0])
    if w > 0:
        time.sleep(w)
    last[0] = time.time()
    r = S.get(url, timeout=120, **kw)
    if r.status_code == 404 and "ids.si.edu" in url:
        print("404", url, flush=True)
        return None
    if r.status_code != 200:
        sys.exit(
            f"STOP: HTTP {r.status_code} {url.replace(KEY, 'KEY')}: {r.text[:300]}"
        )
    return r


QUERIES = [
    "purpurata",
    "intermedia",
]  # unit filter in q; genus-qualified queries are subsets
recs = {}
for q in QUERIES:
    start = 0
    while True:
        fn = f"{OUT}/api_{q.replace(' ', '_')}_{start}.json"
        if os.path.exists(fn):
            d = json.load(open(fn))
        else:
            qq = f'{q} AND unit_code:"OFEO-SG"'
            u = (
                f"https://api.si.edu/openaccess/api/v1.0/search?q={urllib.parse.quote(qq)}&rows=100&start={start}"
                f"&api_key={KEY}"
            )
            d = get(u).json()
            json.dump(d, open(fn, "w"))
        rows = d["response"]["rows"]
        for r in rows:
            recs[r["id"]] = r
        print(q, start, d["response"]["rowCount"], len(rows), flush=True)
        start += 100
        if start >= d["response"]["rowCount"] or not rows:
            break

out, n_img, missing = [], 0, []
for r in recs.values():
    c = r["content"]
    dnr = c.get("descriptiveNonRepeating", {})
    ft = c.get("freetext", {})
    title = r.get("title") or dnr.get("title", {}).get("content", "")
    sci = " ".join(c.get("indexedStructured", {}).get("scientific_name", []))
    tl = (title + " " + sci).lower()
    sp = (
        "purpurata"
        if "purpurata" in tl
        else "intermedia"
        if re.search(r"\bintermedia\b", tl)
        else ""
    )
    if r.get("unitCode") != "OFEO-SG" or not sp:
        continue
    genus = [x["content"] for x in ft.get("taxonomicName", []) if x["label"] == "Genus"]
    acc = "|".join(
        x["content"] for x in ft.get("identifier", []) if "Accession" in x["label"]
    )
    notes = " | ".join(
        f"{x['label']}: {x['content']}"
        for k in ("notes", "physicalDescription")
        for x in ft.get(k, [])
    )
    rights = "|".join(x["content"] for x in ft.get("objectRights", []))
    media = (dnr.get("online_media") or {}).get("media", [])
    base = dict(
        record_id=dnr.get("record_ID", r["id"]),
        si_id=r["id"],
        title=title,
        scientific_name=sci,
        genus="|".join(genus),
        species=sp,
        accession=acc,
        notes=notes,
        rights=rights,
        n_media=len(media),
    )
    if not media:
        out.append(
            dict(base, media_id="", caption="", alt_desc="", path="", unavailable=0, media_license="")
        )
        continue
    for m in media:
        if m.get("type") != "Images":
            continue
        res = {x["label"]: x["url"] for x in m.get("resources", [])}
        fn = f"{IMG}/{m['idsId']}.jpg"
        if not (os.path.exists(fn) and os.path.getsize(fn) > 0):
            # screen size first; some media lack it (deliveryService 404s), then the high-res JPEG
            for url in (res.get("Screen Image"), res.get("High-resolution JPEG"), m.get("content")):
                rr = get(url) if url else None
                if rr is not None:
                    break
            if rr is None:
                print("UNAVAILABLE (all renditions 404):", m["idsId"], flush=True)
                missing.append(m["idsId"])
            else:
                open(fn + ".tmp", "wb").write(rr.content)
                os.replace(fn + ".tmp", fn)
                n_img += 1
        out.append(
            dict(
                base,
                media_id=m["idsId"],
                caption=m.get("caption", ""),
                alt_desc=m.get("extDescrAccessibility", ""),
                path=fn if os.path.exists(fn) else "",
                unavailable=int(not os.path.exists(fn)),
                media_license=(m.get("usage") or {}).get("access", ""),
            )
        )
F = list(out[0].keys())
with open(f"{OUT}/records.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=F, delimiter="\t")
    w.writeheader()
    w.writerows(out)
recs_sp = {}
for o in out:
    recs_sp.setdefault(o["species"], set()).add(o["record_id"])
print(
    "records:",
    {k: len(v) for k, v in recs_sp.items()},
    "with images:",
    len({o["record_id"] for o in out if o["path"]}),
    "images:",
    sum(1 for o in out if o["path"]),
    "downloaded now:",
    n_img,
)
print("unavailable media:", missing)
