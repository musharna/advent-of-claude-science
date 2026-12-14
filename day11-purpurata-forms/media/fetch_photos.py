"""Downloads the 4 photos the explainer shows into media/photos/ (gitignored), each with a .json credit sidecar.
Licenses: Wikimedia Commons checked through its API; Flickr from the harvest manifest (data/manifest_U2b.csv);
Smithsonian Gardens images are CC0. Skips photos already present; rewrites media/credits.txt from the sidecars.
Run from anywhere: python3 -I media/fetch_photos.py"""

import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = os.path.dirname(HERE)
UA = {"User-Agent": "advent-of-claude-science/1.0 (research figure)"}
OPEN = (
    "CC BY 2.0",
    "CC BY 3.0",
    "CC BY 4.0",
    "CC BY-SA 2.0",
    "CC BY-SA 3.0",
    "CC BY-SA 4.0",
    "CC0",
)
PHOTOS = [  # (source, id, where the explainer shows it)
    ("flickr", "8317941750", "training photo, steps 1-2 (carnea)"),
    (
        "commons",
        "File:Cattleya purpurata fma. werkhauserii ‘Superior Labio’ (Lindl. & Paxton) Rollisson ex "
        "Lindl., Gard. Chron. 1855 319 (1855) (49997472787).jpg",
        "training photo, step 1 (werkhauserii; same photo as Flickr 49997472787)",
    ),
    ("si", "SG-2009-1651_A_JO", "test plant, step 4 (carnea)"),
    ("si", "SG-2008-3286_A_JO3", "test plant, step 4 miss (schusteriana)"),
]
FONTS = [
    "Inter (The Inter Project Authors), SIL Open Font License 1.1 (media/fonts/OFL_Inter.txt)",
    "IBM Plex Mono (IBM Corp.), SIL Open Font License 1.1 (media/fonts/OFL_IBMPlexMono.txt)",
]


def key(kind, ident):
    return (
        f"flickr_{ident}"
        if kind == "flickr"
        else re.sub(r"[^A-Za-z0-9]+", "_", ident)[-60:]
    )


def record(kind, ident):
    if kind == "commons":
        q = urllib.parse.urlencode(
            dict(
                action="query",
                titles=ident,
                prop="imageinfo",
                iiprop="url|extmetadata",
                iiurlwidth=1000,
                format="json",
            )
        )
        req = urllib.request.Request(
            "https://commons.wikimedia.org/w/api.php?" + q, headers=UA
        )
        ii = list(
            json.load(urllib.request.urlopen(req, timeout=60))["query"][
                "pages"
            ].values()
        )[0]["imageinfo"][0]
        m = ii["extmetadata"]
        lic = m["LicenseShortName"]["value"]
        artist = re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()
        return lic, dict(
            credit=f"{artist}, {lic}, Wikimedia Commons ({ii['descriptionurl']})",
            url=ii["thumburl"],
        )
    if kind == "flickr":
        row = next(
            r
            for r in csv.DictReader(open(f"{DAY}/data/manifest_U2b.csv"))
            if r["id"] == ident
        )
        lic = {
            d["id"]: d["name"]
            for d in json.load(open(f"{DAY}/data/flickr_licenses.json"))["licenses"][
                "license"
            ]
        }[int(row["license"])]
        page = f"https://www.flickr.com/photos/{row['owner']}/{ident}"
        return lic, dict(
            credit=f"{row['ownername']}, {lic}, Flickr ({page})",
            url=row["url"].replace("_z.jpg", "_b.jpg"),
        )
    return "CC0", dict(
        credit=f"Smithsonian Gardens ({ident}, photo James Osen), CC0",
        url=f"https://ids.si.edu/ids/deliveryService?id={ident}&max=1200",
    )


os.makedirs(f"{HERE}/photos", exist_ok=True)
for kind, ident, _ in PHOTOS:
    path, meta = (
        f"{HERE}/photos/{key(kind, ident)}.jpg",
        f"{HERE}/photos/{key(kind, ident)}.json",
    )
    if os.path.exists(path) and os.path.exists(meta):
        continue
    lic, rec = record(kind, ident)
    assert lic in OPEN, (ident, lic)
    time.sleep(2)
    body = urllib.request.urlopen(
        urllib.request.Request(rec["url"], headers=UA), timeout=60
    ).read()
    assert body[:3] == b"\xff\xd8\xff", (ident, body[:60])
    open(path, "wb").write(body)
    json.dump(rec, open(meta, "w"))
    print("fetched", path)

with open(f"{HERE}/credits.txt", "w") as fh:
    fh.write(
        "Photos in media/explainer.mp4 and its stills (licenses checked on download by media/fetch_photos.py):\n"
    )
    for kind, ident, role in PHOTOS:
        fh.write(
            f"{role}: {json.load(open(f'{HERE}/photos/{key(kind, ident)}.json'))['credit']}\n"
        )
    fh.write("Fonts:\n" + "".join(f"{f}\n" for f in FONTS))
    fh.write("Analysis: Claude for Jaret Arnold\n")
