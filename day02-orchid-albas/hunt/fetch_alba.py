"""Metadata for the iNat Cypripedium acaule f. albiflorum observations (taxon 204629): first photo, license, dates.
Writes manifest.json in the holdout manifest format (obs_id, url_large, license, ..., set='alba')."""
import json, time, urllib.request, urllib.parse, sys, signal
signal.signal(signal.SIGALRM, lambda *_: sys.exit("aborting: walltime guard")); signal.alarm(600)
UA = {"User-Agent": "orchid-holdout-eval/0.1"}; last = [0.0]
def get(path, **p):
    for a in range(4):
        dt = time.time() - last[0]
        if dt < 1.1: time.sleep(1.1 - dt)
        last[0] = time.time()
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.inaturalist.org/v1/{path}?" + urllib.parse.urlencode(p), headers=UA), timeout=60))
        except Exception as e: print("retry", e, file=sys.stderr); time.sleep(5)
    sys.exit(f"FAIL {path}")
ids = [i for i, q in json.load(open(sys.argv[1])) if q == "research"]
out = []
for s in range(0, len(ids), 200):
    for o in get("observations", id=",".join(map(str, ids[s:s+200])), per_page=200)["results"]:
        t = o.get("taxon") or {}
        if not o.get("photos") or t.get("id") != 204629: continue
        p = o["photos"][0]
        out.append({"obs_id": o["id"], "taxon_name": t.get("name"), "taxon_rank": t.get("rank"), "taxon_id": t.get("id"),
                    "photo_id": p["id"], "photo_url": p["url"], "url_large": p["url"].replace("/square.", "/large."),
                    "license": p.get("license_code"), "observed_on": o.get("observed_on"), "created_at": o.get("created_at"),
                    "user_id": (o.get("user") or {}).get("id"), "label": "Cypripedium acaule", "form": "albiflorum", "set": "alba"})
json.dump(out, open("manifest.json", "w"))
import collections
print("RG ids", len(ids), "| manifest", len(out), "| licenses", collections.Counter(m["license"] for m in out).most_common(6),
      "| open-data", sum("inaturalist-open-data" in m["url_large"] for m in out))
