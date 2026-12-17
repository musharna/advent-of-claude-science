# New bird-droppings target candidates (PREREG.md section 2): Openverse cc0/by/by-sa, pages 1-3 of 20 per query, titles
# naming an animal dropped, duplicate ids/urls and used ids skipped;
# Wikimedia files fetched as 960 px thumbnails. Output: photos/new/<query>/<id>.jpg, cand_new.csv.
import csv, os, re, signal, sys, urllib.parse
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel6")
from common6 import OLD, get
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(5400)
QUERIES = ["bird droppings", "bird poop", "bird dropping", "pigeon droppings", "bird poo", "seagull poop", "bird droppings on car",
           "bird poop on car", "bird mess"]
BAD = ("moth", "caterpillar", "spider", "insect", "mimic", "larva", "bug", "butterfly", "beetle")
rows, seen, urls = [], set(), set()


def thumbs(r):
    # Wikimedia 429s full-size downloads and asks for standard thumbnail widths: try 960 px, then the original, then
    # Openverse's own thumbnail.
    u = r["url"]; m = re.match(r"https://upload.wikimedia.org/wikipedia/commons/(\w/\w\w)/(.+)$", u)
    return ([f"https://upload.wikimedia.org/wikipedia/commons/thumb/{m[1]}/{m[2]}/960px-{m[2]}"] if m else []) + [u, r["thumbnail"]]
for q in QUERIES:
    d = f"photos/new/{q.replace(' ', '_')}"; os.makedirs(d, exist_ok=True); n = 0
    for pg in (1, 2, 3):
        try:
            res = get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({"q": q, "license": "cc0,by,by-sa", "page_size": 20, "page": pg}))["results"]
        except RuntimeError as e:
            sys.stderr.write(f"page failed {q} {pg} {e}\n"); break
        for r in res:
            if r["id"] in seen or r["id"] in OLD or r["url"] in urls or any(b in (r.get("title") or "").lower() + " " for b in BAD):
                continue
            seen.add(r["id"]); urls.add(r["url"]); f = f"{d}/{r['id']}.jpg"
            src = "cached" if os.path.exists(f) else None
            for u in ([] if src else thumbs(r)):
                try:
                    b = get(u, raw=True, tries=2); open(f, "wb").write(b); src = u; break
                except Exception as e:
                    sys.stderr.write(f"fail {u[:100]} {e}\n")
            if src is None:
                sys.stderr.write(f"skip {r['id']}\n"); continue
            rows.append(dict(system="droppings", role="target", taxon="ov:" + q, obs=r["id"], photo=r["id"], file=os.path.abspath(f),
                             license=r["license"], credit=r.get("attribution") or "", species="ov:" + q,
                             url=r.get("foreign_landing_url") or r["url"]))
            n += 1
        if len(res) < 20:
            break
    print(q, n, flush=True)
with open("cand_new.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows), flush=True)
