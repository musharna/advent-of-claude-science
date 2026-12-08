"""PREREG B candidates: wild obs NOT in project 4388 whose description or tags say leucistic/albino (white set) or
melanistic (squirrel only), open-licensed first photo. Drops photo ids already in data/manifest.json and, for the
squirrel, observers in the pilot's half A. Usage: python3 -I 11_fetch_offproject.py OUT_manifest_b.json"""

import json
import random
import signal
import sys
import time
import urllib.parse
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
sys.path.insert(
    0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))
)
import numpy as np
from lib import observer_split

H = {"User-Agent": "advent-research/1.0"}
LIC = "cc-by,cc-by-nc,cc-by-sa,cc-by-nd,cc-by-nc-sa,cc-by-nc-nd,cc0"
SPECIES = [
    ("Sciurus carolinensis", 46017),
    ("Turdus migratorius", 12727),
    ("Buteo jamaicensis", 5212),
    ("Passer domesticus", 13858),
    ("Corvus brachyrhynchos", 8021),
]
CAP = 120


def get(p):
    for k in range(4):
        try:
            time.sleep(1.1)
            u = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(
                p
            )
            return json.load(
                urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
            )
        except Exception as e:
            sys.stderr.write(f"retry {k} {e!r}\n")
            time.sleep(5 * (k + 1))
    raise RuntimeError(f"API failed 4x: {p}")


def row(o, sp, kind, query):
    p = o["photos"][0]
    if not p.get("license_code") or "inaturalist-open-data" not in p["url"]:
        return None
    return {
        "obs_id": o["id"],
        "photo_id": p["id"],
        "license": p["license_code"],
        "species": sp,
        "taxon_name": o["taxon"]["name"],
        "group": "offproject",
        "kind": kind,
        "query": query,
        "user_id": o["user"]["id"],
        "quality": o["quality_grade"],
        "observed_on": o.get("observed_on"),
        "url": p["url"].replace("/square.", "/medium."),
    }


pilot = json.load(open("data/manifest.json"))
pilot_photos = {x["photo_id"] for x in pilot}
build = [x for x in pilot if x["group"] == "build"]
A = observer_split(np.array([x["user_id"] for x in build]))
half_a_users = {x["user_id"] for x, a in zip(build, A) if a}

rng = random.Random(20261206)
man, log = [], {}
jobs = [(sp, tid, "white", ["leucistic", "albino"]) for sp, tid in SPECIES]
jobs.append(("Sciurus carolinensis", 46017, "melanistic", ["melanistic"]))
for sp, tid, kind, words in jobs:
    obs = {}
    for q in words:
        for so in ("description", "tags"):
            for page in range(1, 6):
                r = get(
                    {
                        "taxon_id": tid,
                        "q": q,
                        "search_on": so,
                        "not_in_project": 4388,
                        "captive": "false",
                        "photo_license": LIC,
                        "per_page": 200,
                        "page": page,
                        "order_by": "id",
                    }
                )
                for o in r["results"]:
                    if o["photos"] and o.get("taxon"):
                        obs.setdefault(o["id"], (o, f"{q}/{so}"))
                if page * 200 >= r["total_results"]:
                    break
    rows = [x for x in (row(o, sp, kind, q) for o, q in obs.values()) if x]
    n0 = len(rows)
    rows = [x for x in rows if x["photo_id"] not in pilot_photos]
    if sp == "Sciurus carolinensis":
        rows = [x for x in rows if x["user_id"] not in half_a_users]
    rng.shuffle(rows)
    log[f"{sp} {kind}"] = {
        "obs": len(obs),
        "open": n0,
        "after_drops": len(rows),
        "kept": min(CAP, len(rows)),
    }
    man += rows[:CAP]
    print(sp, kind, log[f"{sp} {kind}"], flush=True)
json.dump(man, open(sys.argv[1], "w"), indent=0)
json.dump(log, open(sys.argv[1].replace(".json", "_log.json"), "w"), indent=1)
print(len(man), "rows")
