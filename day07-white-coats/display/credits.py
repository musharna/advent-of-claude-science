"""Live license + credit check for the chosen tiles: iNaturalist API, one request a second.
Fails if any chosen photo is no longer CC BY or CC0. Run from coat-direction -> data/credits.json"""
import json, signal, sys, time, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(300)
C = json.load(open("data/chosen.json"))
out = {}
for k, x in C.items():
    r = urllib.request.Request(f"https://api.inaturalist.org/v1/observations/{x['obs_id']}",
                               headers={"User-Agent": "coat-direction-credits/1.0"})
    o = json.load(urllib.request.urlopen(r, timeout=30))["results"][0]
    p = next(p for p in o["photos"] if p["id"] == x["photo_id"])
    lic = p["license_code"]
    assert lic in ("cc-by", "cc0"), (k, x["photo_id"], lic)
    u = o["user"]
    out[k] = dict(obs_id=x["obs_id"], photo_id=x["photo_id"], license=lic, attribution=p["attribution"],
                  name=u.get("name") or u["login"], login=u["login"])
    time.sleep(1.0)
json.dump(out, open("data/credits.json", "w"), indent=1)
print(len(out), "open", sorted({v["license"] for v in out.values()}), len({v["name"] for v in out.values()}), "names")
