# Open-licensed (CC0, CC BY) research-grade iNaturalist photos for the mimic panel (panel.py):
# one photo per observation, by votes; 40 per relative/target taxon, 120 per mimic split over its taxa.
# Output: photos/<mimic>/<role>/<taxon>/<obs>_<photo>.jpg and photos.csv. Usage: python fetch_inat.py
import csv
import json
import os
import signal
import sys
import time
import urllib.parse
import urllib.request

from panel import PANEL

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(4 * 3600)
API = "https://api.inaturalist.org/v1"
UA = {"User-Agent": "advent-science-fetch/0.1"}
Q = "quality_grade=research&photo_license=cc0,cc-by&photos=true&order_by=votes"


def get(url):
    for k in range(5):
        try:
            time.sleep(1.1)
            return json.load(
                urllib.request.urlopen(
                    urllib.request.Request(url, headers=UA), timeout=60
                )
            )
        except Exception as e:
            sys.stderr.write(f"retry {k} {url[:90]} {e}\n")
            time.sleep(10 * (k + 1))
    raise RuntimeError(url)


rows, seen = [], set()
for mimic, p in PANEL.items():
    for role in ("mimic", "relative", "target"):
        cap = 120 // len(p[role]) if role == "mimic" else 40
        for name in p[role]:
            t = [
                r
                for r in get(f"{API}/taxa?q={urllib.parse.quote(name)}&per_page=10")[
                    "results"
                ]
                if r["name"] == name
            ]
            if not t:
                raise SystemExit(f"no iNaturalist taxon named {name}")
            d = f"photos/{mimic}/{role}/{name.replace(' ', '_')}"
            os.makedirs(d, exist_ok=True)
            res = get(f"{API}/observations?taxon_id={t[0]['id']}&{Q}&per_page={cap}")[
                "results"
            ]
            for o in res:
                ph = next(
                    (
                        x
                        for x in o["photos"]
                        if x.get("license_code") in ("cc0", "cc-by")
                    ),
                    None,
                )
                if not ph or ph["id"] in seen:
                    continue
                seen.add(ph["id"])
                f = f"{d}/{o['id']}_{ph['id']}.jpg"
                if not os.path.exists(f):
                    try:
                        time.sleep(1.0)
                        url = ph["url"].replace("square", "large")
                        data = urllib.request.urlopen(
                            urllib.request.Request(url, headers=UA), timeout=60
                        ).read()
                        open(f, "wb").write(data)
                    except Exception as e:
                        sys.stderr.write(f"skip {ph['url']} {e}\n")
                        continue
                rows.append(
                    dict(
                        mimic=mimic,
                        role=role,
                        taxon=name,
                        obs=o["id"],
                        photo=ph["id"],
                        file=f,
                        license=ph["license_code"],
                        credit=ph.get("attribution", ""),
                        species=o["taxon"]["name"],
                        url=f"https://www.inaturalist.org/observations/{o['id']}",
                    )
                )
            print(mimic, role, name, len(res), flush=True)
with open("photos.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("DONE", len(rows), flush=True)
