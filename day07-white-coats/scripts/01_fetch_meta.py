"""Build the photo manifest from the iNat API. White forms = project 4388 obs with field 7878 'Aberrant type' in
{leucistic, minor leucistic, albinistic}, wild (captive=false). Normals = random research-grade wild obs not in 4388.
First photo of each obs, kept only if openly licensed (served from the inaturalist-open-data S3 bucket).
Usage: python3 -I 01_fetch_meta.py OUT_manifest.json"""

import collections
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
H = {"User-Agent": "advent-research/1.0"}
WHITE = ["leucistic", "minor leucistic", "albinistic"]
LIC = "cc-by,cc-by-nc,cc-by-sa,cc-by-nd,cc-by-nc-sa,cc-by-nc-nd,cc0"
BUILD = ("Sciurus carolinensis", 46017)
TRANSFER = [
    ("Odocoileus virginianus", 42223),
    ("Procyon lotor", 41663),
    ("Tamias striatus", 46217),
    ("Turdus migratorius", 12727),
    ("Buteo jamaicensis", 5212),
    ("Passer domesticus", 13858),
    ("Corvus brachyrhynchos", 8021),
    ("Plethodon cinereus", 27186),
]
HARDNEG = [
    ("Ardea alba", 4956, None),
    ("Egretta thula", 4940, None),
    ("Cygnus olor", 6921, None),
    ("Lepus americanus", 43128, "12,1,2"),
    ("Vulpes lagopus", 42076, "12,1,2,3"),
]
N_NORM = {"build": 400, "transfer": 150, "hardneg": 100}
WHITE_CAP = 150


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


def row(o, sp, group, label, sub):
    p = o["photos"][0]
    if not p.get("license_code") or "inaturalist-open-data" not in p["url"]:
        return None
    return {
        "obs_id": o["id"],
        "photo_id": p["id"],
        "license": p["license_code"],
        "species": sp,
        "taxon_name": o["taxon"]["name"],
        "group": group,
        "label": label,
        "aberrant": sub,
        "user_id": o["user"]["id"],
        "quality": o["quality_grade"],
        "observed_on": o.get("observed_on"),
        "url": p["url"].replace("/square.", "/medium."),
    }


rng = random.Random(20261204)
man = []
log = {}


def whites(sp, tid, group, cap):
    obs = {}
    for v in WHITE:
        for page in range(1, 30):
            r = get(
                {
                    "project_id": 4388,
                    "taxon_id": tid,
                    "captive": "false",
                    "field:Aberrant type": v,
                    "per_page": 200,
                    "page": page,
                    "order_by": "id",
                }
            )
            for o in r["results"]:
                vals = {f["value"] for f in o.get("ofvs", []) if f["field_id"] == 7878}
                if o["photos"] and o.get("taxon") and not (vals - set(WHITE)):
                    obs[o["id"]] = (o, v)  # drop obs also carrying a non-white value
            if page * 200 >= r["total_results"]:
                break
    rows = [x for x in (row(o, sp, group, 1, v) for o, v in obs.values()) if x]
    log[sp + " white"] = {"fetched": len(obs), "open_licensed": len(rows)}
    rng.shuffle(rows)
    return rows[:cap] if cap else rows


def normals(sp, tid, group, n, months=None):
    seen = {}
    # order_by=random returns the same 200 on repeat calls; draw pages of 5 below many random id cut-points (spreads date/season)
    for _ in range(120):
        p = {
            "taxon_id": tid,
            "quality_grade": "research",
            "captive": "false",
            "not_in_project": 4388,
            "photo_license": LIC,
            "order_by": "id",
            "order": "desc",
            "per_page": 5,
            "id_below": rng.randint(2_000_000, 418_000_000),
        }
        if months:
            p["month"] = months
        for o in get(p)["results"]:
            if o["photos"] and o.get("taxon"):
                x = row(o, sp, group, 0, None)
                if x:
                    seen[o["id"]] = x
        if len(seen) >= 1.2 * n:
            break
    rows = list(seen.values())
    rng.shuffle(rows)
    log[sp + " normal"] = {"got": len(rows)}
    return rows[:n]


man += whites(*BUILD, "build", None) + normals(*BUILD, "build", N_NORM["build"])
for sp, tid in TRANSFER:
    man += whites(sp, tid, "transfer", WHITE_CAP) + normals(
        sp, tid, "transfer", N_NORM["transfer"]
    )
    print(sp, flush=True)
for sp, tid, m in HARDNEG:
    man += normals(sp, tid, "hardneg", N_NORM["hardneg"], m)
    print(sp, flush=True)
assert len({(x["obs_id"]) for x in man}) == len(man), "duplicate obs across sets"
json.dump(man, open(sys.argv[1], "w"), indent=0)
print(json.dumps(log, indent=1))
c = collections.Counter((x["species"], x["label"]) for x in man)
for k, v in sorted(c.items()):
    print(k, v)
print("TOTAL", len(man))
