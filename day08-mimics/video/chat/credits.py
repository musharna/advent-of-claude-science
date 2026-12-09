# Live license + credit check for every photo in the Day 8 video (iNaturalist API, one request a second).
# Fails if any photo is no longer CC BY or CC0. Output: credits.json {file: {credit, license, url}}. Usage: python credits.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import json, signal, sys, time, urllib.request
import pandas as pd
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
D8 = os.path.join(HERE, "..", "..", "panel")
P = pd.read_csv(f"{D8}/photos.csv").set_index("file")
X = pd.read_csv(f"{D8}/examples.csv").set_index(["mimic", "role"])
FILES = ["photos/ant_spider/target/Formica/164495603_284616165.jpg", "photos/ant_spider/relative/Evarcha/81058805_132908939.jpg",
         "photos/ant_spider/mimic/Myrmarachne/1998010_2430799.jpg", "photos/clearwing/mimic/Pennisetia/186550905_326032346.jpg",
         "photos/coral_mimic/mimic/Lampropeltis_pyromelana/80171314_131373806.jpg", "photos/owl_butterfly/mimic/Caligo/59124333_94448631.jpg"]
FILES += [X.file[k, "mimic"] for k in ("ant_spider", "clearwing", "coral_mimic", "orchid_mantis", "dracula", "owl_butterfly") if X.file[k, "mimic"] not in FILES]
out = {}
for f in FILES:
    obs, photo = (int(v) for v in f.rsplit("/", 1)[1][:-4].split("_"))
    r = urllib.request.Request(f"https://api.inaturalist.org/v1/observations/{obs}", headers={"User-Agent": "advent-credits/1.0"})
    o = json.load(urllib.request.urlopen(r, timeout=30))["results"][0]
    p = next(p for p in o["photos"] if p["id"] == photo)
    lic = p["license_code"]
    assert lic in ("cc-by", "cc0"), (f, lic)
    name = (o["user"].get("name") or o["user"]["login"]).strip()
    out[f] = dict(credit=name if lic == "cc-by" else None, license=lic.upper().replace("-", " "),
                  url=f"https://www.inaturalist.org/observations/{obs}", attribution=p["attribution"])
    print(lic, "|", p["attribution"], "| csv:", P.license[f], flush=True)
    time.sleep(1)
json.dump(out, open(os.path.join(HERE, "credits.json"), "w"), indent=1)
