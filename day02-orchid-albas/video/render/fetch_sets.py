"""Fetch live iNat license + attribution for (a) confirmed albas (one per species, 118) and (b) the pinkest openly licensed
ordinary C. acaule photos in map.json (field tiles). Keeps CC0 / CC BY / CC BY-SA only, verified against the live photo.
Writes data/albas_open.json, data/field_pink.json."""
import csv, json, re, signal, sys, time, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
OPEN = ("cc0", "cc-by", "cc-by-sa")
def obs_batch(ids):
    out = {}
    for i in range(0, len(ids), 30):
        q = urllib.request.Request("https://api.inaturalist.org/v1/observations?per_page=30&id=" + ",".join(ids[i:i + 30]), headers={"User-Agent": "advent-credits/1.0"})
        for o in json.load(urllib.request.urlopen(q, timeout=60))["results"]: out[str(o["id"])] = o
        time.sleep(2.0)
    return out
# (a) albas
conf = list(csv.DictReader(open("/home/mjarnold/collect/alba_2026-11/out/confirmed_forms.csv")))
ia = [r for r in conf if r["source"] == "inaturalist"]
O = obs_batch(sorted({re.search(r"observations/(\d+)", r["inat_link"]).group(1) for r in ia}))
albas = []
for r in ia:
    o = O.get(re.search(r"observations/(\d+)", r["inat_link"]).group(1))
    k = int(re.search(r"_(\d+)\.\w+$", r["file"]).group(1))
    if not o or k >= len(o["photos"]): continue
    ph = o["photos"][k]; lic = ph.get("license_code")
    if lic in OPEN: albas.append(dict(species=r["binomial"], genus=r["genus"], path=r["desktop_path"], obs=r["inat_link"], license=lic, attribution=ph["attribution"], pigment=float(r["photo_pigment"])))
print("albas: confirmed", len(conf), "inat", len(ia), "open", len(albas), "genera", len({a["genus"] for a in albas}))
json.dump(albas, open("data/albas_open.json", "w"), indent=1)
# (b) field: pinkest openly licensed ordinary photos
M = json.load(open("map.json"))
cand = sorted([r for r in M["rows"] if r["kind"] == "ordinary" and (r["license"] or "").lower() in OPEN], key=lambda r: r["x"])[:140]
O = obs_batch(sorted({r["obs"] for r in cand}))
field = []
for r in cand:
    o = O.get(r["obs"]); ph = [p for p in (o or {}).get("photos", []) if str(p["id"]) == r["photo_id"]]
    if ph and ph[0].get("license_code") in OPEN: field.append(dict(r, license_live=ph[0]["license_code"], attribution=ph[0]["attribution"]))
print("field: candidates", len(cand), "open live", len(field))
json.dump(field, open("data/field_pink.json", "w"), indent=1)
