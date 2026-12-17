# iNaturalist English common names for panel8 taxa not in panel7's name files: target taxa (panel2/3/4 iNaturalist
# targets, Day 8 targets), hoverfly species, Day 6 bee/wasp genera. As panel7 fetch_names.py: one request per taxon
# (a rank-filtered retry if no exact match), >= 2 s apart, exact scientific-name match. Output: inat_new.csv.
import json, signal, sys, time, urllib.parse, urllib.request
import pandas as pd
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1500)
from lists import P7, systems
have = set()
for f in (f"{P7}/inat_names.csv", f"{P7}/day08/inat_names.csv", f"{P7}/day06/inat_names.csv"):
    have |= set(pd.read_csv(f).taxon)
need = sorted({t for p in systems().values() for t in p["mimic"] + p["relative"] + p["target"] + p.get("extra_taxa", [])} - have)
print(len(need), "taxa to fetch", flush=True)
UA = {"User-Agent": "advent-science-fetch/0.1"}
def search(**kw):
    for k in range(4):
        try:
            time.sleep(2.0)
            u = "https://api.inaturalist.org/v1/taxa?" + urllib.parse.urlencode({"is_active": "true", "per_page": 10, "locale": "en", **kw})
            return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read())["results"]
        except Exception as e:
            sys.stderr.write(f"retry {k} {kw} {e}\n"); time.sleep(10 * (k + 1))
    raise RuntimeError(kw)
import ast, os
done = {}
if os.path.exists("fetch_names.log"):
    for line in open("fetch_names.log"):
        if line.startswith("{"):
            d = ast.literal_eval(line); done[d["taxon"]] = d
rows = []
for t in need:
    if t in done:
        rows.append(done[t]); print(done[t], flush=True); continue
    hit = [x for x in search(q=t) if x["name"].lower() == t.lower()]
    if not hit:
        hit = [x for x in search(q=t, rank="genus" if " " not in t else "species") if x["name"].lower() == t.lower()]
    if not hit:  # inactive (synonymized) names: search without is_active; none -> no common name
        hit = [x for x in search(q=t, is_active="any") if x["name"].lower() == t.lower()]
    if not hit:
        rows.append(dict(taxon=t, rank="not found", common="")); print(rows[-1], flush=True); continue
    rows.append(dict(taxon=t, rank=hit[0]["rank"], common=hit[0].get("preferred_common_name") or ""))
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv("inat_new.csv", index=False)
print("DONE", len(rows), flush=True)
