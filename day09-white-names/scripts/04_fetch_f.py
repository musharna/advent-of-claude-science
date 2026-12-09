"""PREREG F sets: species choice and photo lists for eight more axes (iNat API, ~1 request/s).
Run from day09-white-names: python3 -I scripts/04_fetch_f.py -> data/manifest_f.json, data/fetch_log_f.json"""
import hashlib, json, os, random, signal, sys, time, urllib.parse, urllib.request

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(4 * 3600)
H = {"User-Agent": "advent-research/1.0"}
LIC = "cc-by,cc-by-nc,cc-by-sa,cc-by-nd,cc-by-nc-sa,cc-by-nc-nd,cc0"
LS = json.load(open("data/labelset_d.json"))
rng = random.Random(20261208)
US = dict(place_id=1, quality_grade="research")
DOMESTIC = {"Homo sapiens", "Anas platyrhynchos", "Columba livia"}


CACHE = "data/api_cache_f"
os.makedirs(CACHE, exist_ok=True)


def get(path, **q):
    u = f"https://api.inaturalist.org/v1/{path}?" + urllib.parse.urlencode(q)
    c = f"{CACHE}/{hashlib.sha1(u.encode()).hexdigest()}.json"
    if os.path.exists(c):
        return json.load(open(c))
    for k in range(6):
        try:
            time.sleep(1.5)
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
            json.dump(r, open(c, "w"))
            return r
        except Exception as e:
            sys.stderr.write(f"retry {k} {e!r}\n")
            time.sleep(60 * (k + 1) if "429" in repr(e) else 5 * (k + 1))
    raise RuntimeError(f"API failed 4x: {path} {q}")


def top_species(n_min, k, captive="false", **q):
    r = get("observations/species_counts", per_page=200, captive=captive, **q)["results"]
    out = [(x["taxon"]["name"], x["taxon"]["id"], x["count"]) for x in r
           if x["taxon"]["rank"] == "species" and x["taxon"]["name"] in LS and x["count"] >= n_min]
    return out[:k]


def obs_rows(n_pages, captive="false", **q):
    rows = {}
    for page in range(1, n_pages + 1):
        r = get("observations", per_page=200, page=page, captive=captive, photo_license=LIC, order_by="id", **q)
        for o in r["results"]:
            if not o.get("photos") or not o.get("taxon"):
                continue
            p = o["photos"][0]
            if not p.get("license_code") or "inaturalist-open-data" not in p["url"]:
                continue
            rows[o["id"]] = dict(obs_id=o["id"], photo_id=p["id"], license=p["license_code"],
                                 taxon_name=o["taxon"]["name"], user_id=o["user"]["id"],
                                 quality=o["quality_grade"], observed_on=o.get("observed_on"),
                                 url=p["url"].replace("/square.", "/medium."))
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


def normals(tid, exclude, **q):
    return pick(obs_rows(3, taxon_id=tid, **(q or dict(US))), 40, exclude=exclude)


for axis, taxa, term, val, nval in [("eggs", "Aves", 1, 7, 2), ("feathers", "Aves", 22, 23, 24),
                                    ("bones", "Mammalia", 22, 27, 24), ("tracks", "Mammalia", 22, 26, 24)]:
    for sp, tid, n in top_species(40, 8, iconic_taxa=taxa, term_id=term, term_value_id=val, **US):
        at = pick(obs_rows(3, taxon_id=tid, term_id=term, term_value_id=val, **US), 40)
        add(axis, sp, "atypical", at)
        add(axis, sp, "normal", normals(tid, {x["obs_id"] for x in at}, term_id=term, term_value_id=nval, **US))

for taxa in ("Aves", "Mammalia"):
    sps = []
    for s in top_species(40, 200, captive="true", iconic_taxa=taxa):
        if s[0] in DOMESTIC or LS[s[0]]["common"].startswith("Domestic"):
            continue
        wild = get("observations", per_page=0, captive="false", taxon_id=s[1], **US)["total_results"]
        if wild >= 5 * s[2]:  # a wild species kept in zoos or rehab, not a domesticated form
            sps.append(s)
        if len(sps) == 4:
            break
    for sp, tid, n in sps:
        at = pick(obs_rows(3, captive="true", taxon_id=tid), 40)
        add("captive", sp, "atypical", at)
        add("captive", sp, "normal", normals(tid, {x["obs_id"] for x in at}))

for axis, queries, taxa in [
    ("trailcam", ["trail cam", "trail camera", "camera trap", "game camera", "game cam"], ["Mammalia"]),
    ("inhand", ["in hand", "bird banding", "banding station", "mist net"], ["Aves"]),
    ("molting", ["molting", "moulting", "mid-molt", "mid molt"], ["Aves", "Mammalia"]),
]:
    counts = {}
    for q in queries:
        for t in taxa:
            for sp, tid, n in top_species(1, 200, q=q, search_on="description,tags", iconic_taxa=t):
                counts.setdefault((sp, tid), []).append((q, n))
    top8 = sorted(counts, key=lambda k: -sum(n for _, n in counts[k]))[:8]
    for (sp, tid), qs in sorted(counts.items()):
        if (sp, tid) not in top8 or sum(n for _, n in qs) < 40:
            continue
        cand = {}
        for q, _ in qs:
            for x in obs_rows(2, taxon_id=tid, q=q, search_on="description,tags"):
                cand[x["obs_id"]] = x
        if len(cand) < 40:
            continue
        at = pick(list(cand.values()), 60)
        add(axis, sp, "candidate", at)
        add(axis, sp, "normal", normals(tid, set(cand)))

json.dump(man, open("data/manifest_f.json", "w"), indent=0)
json.dump(log, open("data/fetch_log_f.json", "w"), indent=1)
print(len(man), "rows", len({x["photo_id"] for x in man}), "unique photos")
