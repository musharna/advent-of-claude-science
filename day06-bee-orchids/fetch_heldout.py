# Held-out photos for the SAM 3 test: observations 61-90 per taxon (page 3 of 30, same order as fetch_inat.py),
# Ophrys species with >=20 observations, the six control orchid genera, four new control genera.
# Output: heldout/<group>/<taxon>/<obs>_<photo>.jpg and heldout.csv. Usage: python fetch_heldout.py
import csv
import json
import os
import signal
import sys
import time
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)
API = "https://api.inaturalist.org/v1"
UA = {"User-Agent": "advent-science-fetch/0.1"}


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


Q = "quality_grade=research&photo_license=cc0,cc-by&photos=true"
seen_obs = {r["obs"] for r in csv.DictReader(open("photos.csv"))}
groups = {}
sc = get(f"{API}/observations/species_counts?taxon_id=57469&{Q}&per_page=200")[
    "results"
]
groups["ophrys"] = [
    (r["taxon"]["id"], r["taxon"]["name"]) for r in sc if r["count"] >= 20
]
CONTROLS = {
    "orchid_control": [
        "Orchis",
        "Anacamptis",
        "Dactylorhiza",
        "Serapias",
        "Himantoglossum",
        "Cephalanthera",
    ],
    "orchid_new": ["Neotinea", "Gymnadenia", "Platanthera", "Epipactis"],
}
for g, names in CONTROLS.items():
    groups[g] = []
    for n in names:
        t = [
            r
            for r in get(f"{API}/taxa?q={n}&rank=genus&per_page=5")["results"]
            if r["name"] == n
        ]
        groups[g].append((t[0]["id"], n))
print({g: len(v) for g, v in groups.items()}, flush=True)
rows, seen = [], set()
for g, taxa in groups.items():
    for tid, name in taxa:
        d = f"heldout/{g}/{name.replace(' ', '_')}"
        os.makedirs(d, exist_ok=True)
        res = get(
            f"{API}/observations?taxon_id={tid}&{Q}&per_page=30&page=3&order_by=votes"
        )["results"]
        for o in res:
            if str(o["id"]) in seen_obs:
                continue
            p = next(
                (p for p in o["photos"] if p.get("license_code") in ("cc0", "cc-by")),
                None,
            )
            if not p or p["id"] in seen:
                continue
            seen.add(p["id"])
            url = p["url"].replace("square", "large")
            f = f"{d}/{o['id']}_{p['id']}.jpg"
            if not os.path.exists(f):
                try:
                    time.sleep(1.0)
                    open(f, "wb").write(
                        urllib.request.urlopen(
                            urllib.request.Request(url, headers=UA), timeout=60
                        ).read()
                    )
                except Exception as e:
                    sys.stderr.write(f"skip {url} {e}\n")
                    continue
            rows.append(
                dict(
                    group=g,
                    taxon=name,
                    obs=o["id"],
                    photo=p["id"],
                    file=f,
                    license=p["license_code"],
                    credit=p.get("attribution", ""),
                    species=o["taxon"]["name"],
                    url=f"https://www.inaturalist.org/observations/{o['id']}",
                )
            )
        print(g, name, len(res), flush=True)
with open("heldout.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("DONE", len(rows), flush=True)
