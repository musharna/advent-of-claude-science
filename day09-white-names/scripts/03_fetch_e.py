"""PREREG E sets: species choice and photo lists for six axes (iNat API, ~1 request/s).
Run from day09-white-names: python3 -I scripts/03_fetch_e.py -> data/manifest_e.json, data/fetch_log.json"""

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
signal.alarm(3 * 3600)
H = {"User-Agent": "advent-research/1.0"}
LIC = "cc-by,cc-by-nc,cc-by-sa,cc-by-nd,cc-by-nc-sa,cc-by-nc-nd,cc0"
LS = json.load(open("data/labelset_d.json"))
rng = random.Random(20261207)


def get(path, **q):
    for k in range(4):
        try:
            time.sleep(1.1)
            u = f"https://api.inaturalist.org/v1/{path}?" + urllib.parse.urlencode(q)
            return json.load(
                urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60)
            )
        except Exception as e:
            sys.stderr.write(f"retry {k} {e!r}\n")
            time.sleep(5 * (k + 1))
    raise RuntimeError(f"API failed 4x: {path} {q}")


def top_species(n_min, k, **q):
    r = get("observations/species_counts", per_page=200, captive="false", **q)[
        "results"
    ]
    out = [
        (x["taxon"]["name"], x["taxon"]["id"], x["count"])
        for x in r
        if x["taxon"]["rank"] == "species"
        and x["taxon"]["name"] in LS
        and x["count"] >= n_min
    ]
    return out[:k]


def obs_rows(n_pages, **q):
    rows = {}
    for page in range(1, n_pages + 1):
        r = get(
            "observations",
            per_page=200,
            page=page,
            captive="false",
            photo_license=LIC,
            order_by="id",
            **q,
        )
        for o in r["results"]:
            if not o.get("photos") or not o.get("taxon"):
                continue
            p = o["photos"][0]
            if not p.get("license_code") or "inaturalist-open-data" not in p["url"]:
                continue
            rows[o["id"]] = dict(
                obs_id=o["id"],
                photo_id=p["id"],
                license=p["license_code"],
                taxon_name=o["taxon"]["name"],
                user_id=o["user"]["id"],
                quality=o["quality_grade"],
                observed_on=o.get("observed_on"),
                url=p["url"].replace("/square.", "/medium."),
            )
        if page * 200 >= r["total_results"]:
            break
    return list(rows.values())


def pick(rows, cap, exclude=()):
    rows = [x for x in rows if x["obs_id"] not in exclude]
    rng.shuffle(rows)
    per_user, out = {}, []
    for x in rows:
        if per_user.get(x["user_id"], 0) < 2 and len(out) < cap:
            per_user[x["user_id"]] = per_user.get(x["user_id"], 0) + 1
            out.append(x)
    return out


man, log = [], {}


def add(axis, sp, kind, rows):
    for x in rows:
        man.append(dict(x, axis=axis, species=sp, kind=kind))
    log[f"{axis}|{sp}|{kind}"] = len(rows)
    print(axis, sp, kind, len(rows), flush=True)


US = dict(place_id=1, quality_grade="research")
ANN = [
    ("dead", 17, 19, 18, [("Aves", 4), ("Mammalia", 4)]),
    ("juvenile", 1, 8, 2, [("Aves", 4), ("Mammalia", 4)]),
    ("female", 9, 10, 11, [("Aves", 8)]),
]
for axis, term, val, nval, groups in ANN:
    for taxa, k in groups:
        for sp, tid, n in top_species(
            40, k, iconic_taxa=taxa, term_id=term, term_value_id=val, **US
        ):
            at = pick(
                obs_rows(3, taxon_id=tid, term_id=term, term_value_id=val, **US), 40
            )
            nr = pick(
                obs_rows(3, taxon_id=tid, term_id=term, term_value_id=nval, **US),
                40,
                exclude={x["obs_id"] for x in at},
            )
            add(axis, sp, "atypical", at)
            add(axis, sp, "normal", nr)


def text_axis(axis, queries, n_min, cap, taxa):
    counts = {}  # summed text hits per species first; fetch rows only for species that can reach n_min
    for q in queries:
        for t in taxa:
            for sp, tid, n in top_species(1, 200, q=q, search_on="description,tags", iconic_taxa=t):
                counts.setdefault((sp, tid), []).append((q, n))
    cand = {}
    for (sp, tid), qs in counts.items():
        if sum(n for _, n in qs) < n_min:
            continue
        cand[(sp, tid)] = {}
        for q, _ in qs:
            for x in obs_rows(2, taxon_id=tid, q=q, search_on="description,tags"):
                cand[(sp, tid)][x["obs_id"]] = x
    return {k: list(v.values()) for k, v in cand.items() if len(v) >= n_min}, cap


def normals(tid, exclude):
    return pick(
        obs_rows(3, taxon_id=tid, quality_grade="research"), 40, exclude=exclude
    )


for axis, queries, n_min, cap, taxa in [
    ("mange", ["mange"], 40, 120, ["Mammalia"]),
    (
        "limb",
        [
            "missing foot",
            "missing leg",
            "three legged",
            "deformed leg",
            "deformed foot",
            "extra leg",
        ],
        20,
        60,
        ["Aves", "Mammalia"],
    ),
]:
    cands, cap = text_axis(axis, queries, n_min, cap, taxa)
    for (sp, tid), rows in sorted(cands.items()):
        at = pick(rows, cap)
        add(axis, sp, "candidate", at)
        add(axis, sp, "normal", normals(tid, {x["obs_id"] for x in rows}))

for sp, tid, n in top_species(20, 200, project_id=62555):
    rows = pick(obs_rows(3, taxon_id=tid, project_id=62555), 60)
    add("beak", sp, "candidate", rows)
    add("beak", sp, "normal", normals(tid, {x["obs_id"] for x in rows}))

json.dump(man, open("data/manifest_e.json", "w"), indent=0)
json.dump(log, open("data/fetch_log.json", "w"), indent=1)
print(len(man), "rows", len({x["photo_id"] for x in man}), "unique photos")
