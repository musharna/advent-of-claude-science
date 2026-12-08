"""Per-species counts of white-form (leucistic / minor leucistic / albinistic) wild animal obs in iNat project 4388 (field 7878)."""
import json, sys, time, signal, urllib.request, urllib.parse, collections
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
UA = {"User-Agent": "advent-research/1.0"}
def get(params):
    u = "https://api.inaturalist.org/v1/observations/species_counts?" + urllib.parse.urlencode(params)
    time.sleep(1.1); return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
cnt = collections.Counter(); meta = {}
for v in ["leucistic", "minor leucistic", "albinistic"]:
    for page in range(1, 20):
        r = get({"project_id": 4388, "taxon_id": 1, "captive": "false", "field:Aberrant type": v, "per_page": 500, "page": page})
        for x in r["results"]:
            t = x["taxon"]; cnt[(t["id"], v)] += x["count"]; meta[t["id"]] = (t["name"], t.get("preferred_common_name"), t.get("iconic_taxon_name"))
        if page * 500 >= r["total_results"]: break
tot = collections.Counter()
for (tid, v), n in cnt.items(): tot[tid] += n
out = [{"taxon_id": t, "name": meta[t][0], "common": meta[t][1], "iconic": meta[t][2], "n_white": n,
        **{v: cnt[(t, v)] for v in ["leucistic", "minor leucistic", "albinistic"]}} for t, n in tot.most_common()]
json.dump(out, open(sys.argv[1], "w"), indent=0)
for o in out[:60]: print(o["n_white"], o["leucistic"], o["minor leucistic"], o["albinistic"], o["iconic"], o["name"], "|", o["common"], o["taxon_id"])
