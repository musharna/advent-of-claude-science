"""Research-grade species counts in a contiguous-US bounding box (Aves, Mammalia). -> data/l48_counts.json"""
import json, signal, sys, time, urllib.parse, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(400)
out = {}
for taxa in ("Aves", "Mammalia"):
    page = 1
    while True:
        q = urllib.parse.urlencode(dict(swlat=24.4, swlng=-125.0, nelat=49.4, nelng=-66.9, quality_grade="research",
                                        iconic_taxa=taxa, per_page=500, page=page, locale="en"))
        r = urllib.request.Request(f"https://api.inaturalist.org/v1/observations/species_counts?{q}",
                                   headers={"User-Agent": "species-count-check/1.0"})
        res = json.load(urllib.request.urlopen(r, timeout=90))["results"]
        for x in res:
            if x["taxon"]["rank"] == "species":
                out[x["taxon"]["name"]] = x["count"]
        print(taxa, page, len(res), flush=True)
        time.sleep(3)
        if len(res) < 500 or page >= 8:
            break
        page += 1
json.dump(out, open(sys.argv[1], "w"))
print(len(out))
