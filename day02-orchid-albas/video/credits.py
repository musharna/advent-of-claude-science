"""iNaturalist attribution + license for every openly licensed photo used, one batched API request per 100 observations."""
import csv, json, re, signal, sys, time, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r["license"] in ("cc0", "cc-by", "cc-by-sa")]
assert all(r["source"] == "inaturalist" for r in rows), {r["source"] for r in rows}
obs = sorted({r["source_id"].split("_")[0] for r in rows}); got = {}
for i in range(0, len(obs), 100):
    q = urllib.request.Request("https://api.inaturalist.org/v1/observations?per_page=100&id=" + ",".join(obs[i:i + 100]), headers={"User-Agent": "advent-credits/1.0"})
    for o in json.load(urllib.request.urlopen(q, timeout=60))["results"]: got[str(o["id"])] = o
    time.sleep(2)
out = []
for r in rows:
    o, k = r["source_id"].split("_")
    ph = got[o]["photos"][int(k)]
    pid = lambda u: re.search(r"/photos/(\d+)/", u).group(1)
    assert pid(ph["url"]) == pid(r["url"]), (r["source_id"], r["url"], ph["url"])
    out.append(dict(r, license_inat=ph.get("license_code"), attribution=ph["attribution"], observation=f"https://www.inaturalist.org/observations/{o}"))
bad = [d for d in out if d["license_inat"] != d["license"]]
print(len(out), "license mismatches:", [(d["source_id"], d["license"], d["license_inat"]) for d in bad])
json.dump(out, open(sys.argv[2], "w"), indent=1)
