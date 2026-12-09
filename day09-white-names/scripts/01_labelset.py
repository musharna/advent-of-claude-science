"""PREREG D label set: iNat species_counts, United States, research grade; Aves top 1,000 + Mammalia top 500,
plus study species. Run from day09-white-names -> data/labelset_d.json"""
import json, signal, sys, time, urllib.parse, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(300)
out = {}
for taxa, pages in (("Aves", 2), ("Mammalia", 1)):
    for page in range(1, pages + 1):
        q = urllib.parse.urlencode(dict(place_id=1, quality_grade="research", iconic_taxa=taxa, per_page=500,
                                        page=page, locale="en"))
        r = urllib.request.Request(f"https://api.inaturalist.org/v1/observations/species_counts?{q}",
                                   headers={"User-Agent": "albino-pilot-labelset/1.0"})
        res = json.load(urllib.request.urlopen(r, timeout=60))["results"]
        for x in res:
            t = x["taxon"]
            if t["rank"] == "species":
                out[t["name"]] = dict(common=t.get("preferred_common_name") or t["name"], taxa=taxa, n=x["count"])
        print(taxa, page, len(res), flush=True)
        time.sleep(1.5)
STUDY = ["Sciurus carolinensis", "Turdus migratorius", "Buteo jamaicensis", "Passer domesticus",
         "Corvus brachyrhynchos", "Odocoileus virginianus", "Procyon lotor", "Tamias striatus"]
missing = [s for s in STUDY if s not in out]
assert not missing, missing
json.dump(out, open("data/labelset_d.json", "w"), indent=0)
print(len(out), "species", sum(v["taxa"] == "Aves" for v in out.values()), "birds")
