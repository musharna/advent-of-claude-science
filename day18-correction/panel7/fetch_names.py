# iNaturalist English common names for every mimic and relative taxon of panels 2-4 (for PREREG.md test A, level "common").
# One request per taxon (a second, rank-filtered one if the plain search has no exact match), >= 2 s apart; exact
# scientific-name match required. Resumes from fetch_names.log. Output: inat_names.csv (taxon, rank, common).
import ast
import json
import os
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
signal.alarm(1800)
M = "/home/mjarnold/advent-work/mimics"
sys.path[:0] = [f"{M}/panel2", f"{M}/panel3", f"{M}/panel4"]
from panel2 import PANEL2
from panel3 import PANEL3
from panel4 import PANEL4

taxa = sorted(
    {
        t
        for P in (PANEL2, PANEL3, PANEL4)
        for v in P.values()
        for t in v["mimic"] + v["relative"]
    }
)
UA = {"User-Agent": "advent-science-fetch/0.1"}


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


done = {}
if os.path.exists("fetch_names.log"):
    for line in open("fetch_names.log"):
        if line.startswith("{"):
            d = ast.literal_eval(line)
            done[d["taxon"]] = d
rows = []
for t in taxa:
    if t in done:
        rows.append(done[t])
        continue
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
