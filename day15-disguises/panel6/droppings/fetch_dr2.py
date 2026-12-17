# Round-2 bird-droppings candidates (PREREG.md addendum, unplanned): Openverse cc0/by/by-sa, pages 1-12 of 20 per query, titles
# naming an animal dropped, duplicate ids/urls and used ids skipped;
# Wikimedia files skipped (HTTP 429) unless already downloaded. Output: photos/new2/<query>/<id>.jpg, cand_new2.csv.
import csv
import os
import re
import signal
import sys
import urllib.parse

sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel6")
import pandas as pd
from common6 import OLD, get

OLD = OLD | set(pd.read_csv("candidates.csv").obs.astype(str))
KEEP = re.compile(
    r"dropping|poop|\bpoo\b|feces|faeces|excrement|guano|shit|crap", re.IGNORECASE
)
signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(5400)
QUERIES = [
    "bird droppings",
    "bird poop",
    "bird dropping",
    "bird feces",
    "bird excrement",
    "pigeon poop",
    "bird poop on car",
]
BAD = (
    "moth",
    "caterpillar",
    "spider",
    "insect",
    "mimic",
    "larva",
    "bug",
    "butterfly",
    "beetle",
)
rows, seen, urls = [], set(), set()


def thumbs(r):
    u = r["url"]
    m = re.match(r"https://upload.wikimedia.org/wikipedia/commons/(\w/\w\w)/(.+)$", u)
    # Round 2: Wikimedia answered 429 to direct and Openverse-proxied requests (424), so Wikimedia files are skipped
    # unless already downloaded.
    return [] if m else [u, r["thumbnail"]]


for q in QUERIES:
    d = f"photos/new2/{q.replace(' ', '_')}"
    os.makedirs(d, exist_ok=True)
    n = 0
    for pg in range(1, 13):
        try:
            res = get(
                "https://api.openverse.org/v1/images/?"
                + urllib.parse.urlencode(
                    {"q": q, "license": "cc0,by,by-sa", "page_size": 20, "page": pg}
                )
            )["results"]
        except RuntimeError as e:
            sys.stderr.write(f"page failed {q} {pg} {e}\n")
            break
        for r in res:
            if (
                r["id"] in seen
                or r["id"] in OLD
                or r["url"] in urls
                or any(b in (r.get("title") or "").lower() + " " for b in BAD)
                or not KEEP.search(r.get("title") or "")
            ):
                continue
            seen.add(r["id"])
            urls.add(r["url"])
            f = f"{d}/{r['id']}.jpg"
            src = "cached" if os.path.exists(f) else None
            for u in [] if src else thumbs(r):
                try:
                    b = get(u, raw=True, tries=2)
                    open(f, "wb").write(b)
                    src = u
                    break
                except Exception as e:
                    sys.stderr.write(f"fail {u[:100]} {e}\n")
            if src is None:
                sys.stderr.write(f"skip {r['id']}\n")
                continue
            rows.append(
                dict(
                    system="droppings",
                    role="target",
                    taxon="ov:" + q,
                    obs=r["id"],
                    photo=r["id"],
                    file=os.path.abspath(f),
                    license=r["license"],
                    credit=r.get("attribution") or "",
                    species="ov:" + q,
                    url=r.get("foreign_landing_url") or r["url"],
                )
            )
            n += 1
            pd.DataFrame(rows).to_csv("cand_new2.partial.csv", index=False)
        if len(res) < 20:
            break
    print(q, n, flush=True)
with open("cand_new2.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("DONE", len(rows), flush=True)
