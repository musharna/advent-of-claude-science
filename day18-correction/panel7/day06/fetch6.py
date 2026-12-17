# iNaturalist English common names for Day 6 held-out Ophrys and control-orchid taxa (heldout.csv, read only).
# >= 2 s between requests; exact scientific-name match required. Output: inat_names.csv (taxon, rank, common).
import json
import signal
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(900)
UA = {"User-Agent": "advent-science-fetch/0.1"}
taxa = sorted(set(pd.read_csv("/home/mjarnold/advent-of-claude-science/day06-bee-orchids/heldout.csv").taxon))


def search(**kw):
    for k in range(4):
        try:
            time.sleep(2.0)
            u = "https://api.inaturalist.org/v1/taxa?" + urllib.parse.urlencode(
                dict(is_active="true", per_page=10, locale="en", **kw)
            )
            return json.loads(
                urllib.request.urlopen(
                    urllib.request.Request(u, headers=UA), timeout=60
                ).read()
            )["results"]
        except Exception as e:
            sys.stderr.write(f"retry {k} {kw} {e}\n")
            time.sleep(10 * (k + 1))
    raise RuntimeError(kw)


rows = []
for t in taxa:
    hit = [x for x in search(q=t) if x["name"].lower() == t.lower()]
    if not hit:
        hit = [
            x
            for x in search(q=t, rank="genus" if " " not in t else "species")
            if x["name"].lower() == t.lower()
        ]
    if not hit:
        raise RuntimeError(f"no exact iNaturalist match for {t}")
    rows.append(
        dict(
            taxon=t,
            rank=hit[0]["rank"],
            common=hit[0].get("preferred_common_name") or "",
        )
    )
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv("inat_names.csv", index=False)
print("DONE", len(rows), flush=True)
