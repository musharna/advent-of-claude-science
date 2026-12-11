"""PREREG fetch: per species up to 13 research-grade iNat observations per month (150 max) with time and place, and
for each the other angiosperm observations within 25 km in the same month (50 max). Resumable, 1 request/s.
Run from flower-clock: python3 -I fetch.py [--flowering | --fresh] -> data/pairs[_flowering|_c]/<species>.json
--fresh (PREREG C): flowering, 25/month (300 max), skipping A and B photos, neighbor queries on a 0.05° grid."""

import csv
import json
import os
import signal
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
FRESH = "--fresh" in sys.argv  # PREREG C
signal.alarm((48 if FRESH else 10) * 3600)
FLOWERING = FRESH or "--flowering" in sys.argv  # PREREG B: focal photos annotated as flowering
OUT = "data/pairs_c" if FRESH else "data/pairs_flowering" if FLOWERING else "data/pairs"
PER_MONTH, CAP = (25, 300) if FRESH else (13, 150)
FLOWER_Q = dict(term_id=12, term_value_id=13) if FLOWERING else {}
EXTRA = [
    "Tragopogon pratensis",
    "Mirabilis jalapa",
    "Oenothera biennis",
    "Ipomoea purpurea",
]
DROP = {
    "Crepis alpina",
    "Phaecasium lampsanoides",
    "Trichodiadema barbatum",
    "Glottiphyllum linguiforme",
    "Hieracium",
}


def get(p, tries=4):
    u = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(u, headers={"User-Agent": "flower-clock-research/1.0"})
    for k in range(tries):
        time.sleep(1.5)
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:  # retry transient network errors, then fail loud
            sys.stderr.write(f"retry {k + 1}: {e} {u}\n")
            time.sleep(10 * (k + 1))
    raise RuntimeError(f"failed after {tries} tries: {u}")


def solar(o):
    """(solar hour, lat, lng, month) or None; solar hour = UTC + longitude/15."""
    t, loc = o.get("time_observed_at"), o.get("location")
    if not t or not loc:
        return None
    lat, lng = map(float, loc.split(","))
    u = datetime.fromisoformat(t)
    utc = u.hour + u.minute / 60 - u.utcoffset().total_seconds() / 3600
    return (utc + lng / 15) % 24, lat, lng, u.month


names = [r["modern_name"] for r in csv.DictReader(open("data/linnaeus_1751.csv"))]
names = [n for n in dict.fromkeys(names + (EXTRA[:2] if FRESH else EXTRA)) if n not in DROP]


def seen_ids(name):
    """Observation ids already used in A or B for this species."""
    ids = set()
    for d in ("data/pairs", "data/pairs_flowering"):
        f = f"{d}/{name.replace(' ', '_')}.json"
        if os.path.exists(f):
            ids |= {r["id"] for r in json.load(open(f))["rows"]}
    return ids


os.makedirs(OUT, exist_ok=True)
for name in names:
    path = f"{OUT}/{name.replace(' ', '_')}.json"
    if os.path.exists(path):
        continue
    focal = []
    skip = seen_ids(name) if FRESH else set()
    for m in range(1, 13):
        got = get(
            dict(
                taxon_name=name,
                quality_grade="research",
                month=m,
                per_page=100 if FRESH else PER_MONTH,
                order_by="id",
                **FLOWER_Q,
            )
        )["results"]
        focal += [o for o in got if o["id"] not in skip][:PER_MONTH]
    tid = {o["taxon"]["id"] for o in focal}
    rows, cache = [], {}
    for k, o in enumerate(focal[:CAP]):
        if k and k % 50 == 0:
            print(f"  {name}: {k} photos", flush=True)
        s = solar(o)
        if s is None:
            continue
        h, lat, lng, m = s
        qlat, qlng = (round(lat / 0.05) * 0.05, round(lng / 0.05) * 0.05) if FRESH else (lat, lng)
        key = (round(qlat, 2), round(qlng, 2), m)
        if key not in cache:
            cache[key] = get(
                dict(
                    taxon_id=47125,
                    without_taxon_id=",".join(map(str, tid)),
                    quality_grade="research",
                    lat=qlat,
                    lng=qlng,
                    radius=25,
                    month=m,
                    per_page=50,
                )
            )["results"]
        nb = cache[key] if FRESH else cache.pop(key)
        rows.append(
            dict(
                id=o["id"],
                h=h,
                lat=lat,
                lng=lng,
                month=m,
                nb=[[x["id"], s2[0]] for x in nb if (s2 := solar(x))],
            )
        )
    json.dump(
        dict(name=name, taxon_ids=sorted(tid), rows=rows), open(path + ".tmp", "w")
    )
    os.replace(path + ".tmp", path)
    print(name, len(rows), flush=True)
