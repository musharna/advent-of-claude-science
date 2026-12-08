# Open-licensed (CC0, CC BY) research-grade iNaturalist photos for the hoverfly test: Penney et al.
# wasp and bee mimics, their wasp and bee models, non-mimetic flies. One photo per observation, first 40 by votes.
# Output: photos/<group>/<taxon>/<obs>_<photo>.jpg and photos.csv. Usage: python fetch_inat.py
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
import csv as _csv

P = list(_csv.DictReader(open("penney_fidelity.csv")))
NAMES = {
    "wasp_mimic": [r["species"] for r in P if r["model"] == "W"],
    "bee_mimic": [r["species"] for r in P if r["model"] == "B"],
    "wasp": [
        "Vespula vulgaris",
        "Vespula germanica",
        "Dolichovespula maculata",
        "Polistes dominula",
        "Polistes fuscatus",
        "Ancistrocerus parietum",
    ],
    "bee": ["Apis mellifera", "Bombus impatiens", "Bombus lucorum"],
    "fly": [
        "Cheilosia vernalis",
        "Musca domestica",
        "Calliphora vicina",
        "Lucilia sericata",
    ],
}
SYN = {
    "Platycheirus granditarsa": "Platycheirus granditarsis"
}  # iNaturalist: Pyrophaena granditarsis
groups = {}
for g, names in NAMES.items():
    groups[g] = []
    for n in names:
        q = SYN.get(
            n, n
        )  # Penney's spelling -> a name iNaturalist matches (current name or synonym)
        t = [
            r
            for r in get(
                f"{API}/taxa?q={urllib.parse.quote(q)}&rank=species&per_page=10&all_names=true"
            )["results"]
            if q in (r["name"], r.get("matched_term"))
        ]
        if not t:
            raise SystemExit(f"no iNaturalist species named {n}")
        groups[g].append((t[0]["id"], n))
print({g: len(v) for g, v in groups.items()}, flush=True)
rows, seen = [], set()
for g, taxa in groups.items():
    for tid, name in taxa:
        d = f"photos/{g}/{name.replace(' ', '_')}"
        os.makedirs(d, exist_ok=True)
        res = get(f"{API}/observations?taxon_id={tid}&{Q}&per_page=40&order_by=votes")[
            "results"
        ]
        for o in res:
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
with open("photos.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("DONE", len(rows), flush=True)
