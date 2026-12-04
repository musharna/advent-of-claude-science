"""Downloads the paired visible/UV flower photos: Wikimedia Commons Category:Ultraviolet_images_of_
flowers (with license and author) and the uv4plants.org flower gallery; checks each file against
md5_photos.txt. Output: raw/commons/*, raw/uv4plants/*, raw/commons_files.csv. Commons throttles
requests: expect about an hour. Usage: python fetch_photos.py"""

import csv
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
UA = {"User-Agent": "advent-science-research/0.1 (research script)"}
API = "https://commons.wikimedia.org/w/api.php"
GALLERY = "https://www.uv4plants.org/gallery/vis-and-uv-photograph-pairs-flowers/"


def get(url, spacing):
    """GET with the server's Retry-After honored on HTTP 429."""
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                data = r.read()
            time.sleep(spacing)
            return data
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            wait = int(e.headers.get("Retry-After") or 60)
            print(f"429, waiting {wait} s", flush=True)
            time.sleep(wait)


def commons_pages():
    """Category members with imageinfo; the API returns imageinfo for 50 files per request."""
    q = dict(
        action="query",
        format="json",
        generator="categorymembers",
        gcmtype="file",
        gcmlimit="max",
        gcmtitle="Category:Ultraviolet_images_of_flowers",
        prop="imageinfo",
        iiprop="url|size|extmetadata",
        iiextmetadatafilter="LicenseShortName|Artist",
    )
    pages, cont = {}, {}
    while True:
        d = json.loads(get(API + "?" + urllib.parse.urlencode({**q, **cont}), 1))
        for k, p in d.get("query", {}).get("pages", {}).items():
            pages.setdefault(k, p).update({x: v for x, v in p.items() if x == "imageinfo"})
        if "continue" not in d:
            return pages.values()
        cont = d["continue"]


def main():
    want = dict(line.split()[::-1] for line in open(os.path.join(HERE, "md5_photos.txt")))
    os.makedirs(os.path.join(RAW, "commons"), exist_ok=True)
    os.makedirs(os.path.join(RAW, "uv4plants"), exist_ok=True)
    rows = []
    for p in sorted(commons_pages(), key=lambda p: p["title"]):
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", p["title"][5:])
        if "commons/" + name not in want:
            continue  # files added to the category later are not part of this analysis
        ii = p["imageinfo"][0]
        m = ii.get("extmetadata", {})
        path = os.path.join(RAW, "commons", name)
        if not os.path.exists(path):
            open(path, "wb").write(get(ii["url"], 10))
        rows.append(
            dict(
                file=name,
                title=p["title"],
                width=ii["width"],
                height=ii["height"],
                license=m.get("LicenseShortName", {}).get("value", ""),
                author=re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip(),
                page=ii["descriptionurl"],
            )
        )
    with open(os.path.join(RAW, "commons_files.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    html = get(GALLERY, 2).decode("utf-8", "replace")
    for u in sorted(set(re.findall(r'https?://[^"\' >]+?/uploads/20[^"\' >]+?UV\.jpg', html))):
        for url in (u, u[:-6] + ".jpg"):
            path = os.path.join(RAW, "uv4plants", url.split("/")[-1])
            if "uv4plants/" + os.path.basename(path) in want and not os.path.exists(path):
                open(path, "wb").write(get(url, 4))
    bad = [
        f
        for f, h in want.items()
        if not os.path.exists(os.path.join(RAW, f))
        or hashlib.md5(open(os.path.join(RAW, f), "rb").read()).hexdigest() != h
    ]
    if bad:
        raise SystemExit(f"{len(bad)} of {len(want)} photos missing or changed: {bad}")
    print(f"all {len(want)} photos present and unchanged; {len(rows)} Commons files listed")


if __name__ == "__main__":
    main()
