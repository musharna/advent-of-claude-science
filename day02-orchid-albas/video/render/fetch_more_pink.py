"""Append more field tiles to data/field_pink.json: next-pinkest ordinary C. acaule map rows with a live CC0 / CC BY license
(no share-alike). Existing rows keep their indices (FP_SKIP refers to them). Writes chk_more_pink.png for vetting."""
import json, signal, sys, time, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
from PIL import Image
OK = ("cc0", "cc-by")
FP = json.load(open("data/field_pink.json")); have = {r["path"] for r in FP}
M = json.load(open("map.json"))
cand = sorted([r for r in M["rows"] if r["kind"] == "ordinary" and (r["license"] or "").lower() in OK and r["path"] not in have], key=lambda r: r["x"])[:36]
ids = sorted({r["obs"] for r in cand}); O = {}
for i in range(0, len(ids), 30):
    q = urllib.request.Request("https://api.inaturalist.org/v1/observations?per_page=30&id=" + ",".join(ids[i:i + 30]), headers={"User-Agent": "advent-credits/1.0"})
    for o in json.load(urllib.request.urlopen(q, timeout=60))["results"]: O[str(o["id"])] = o
    time.sleep(2.0)
new = []
for r in cand:
    ph = [p for p in O.get(r["obs"], {}).get("photos", []) if str(p["id"]) == r["photo_id"]]
    if ph and ph[0].get("license_code") in OK: new.append(dict(r, license_live=ph[0]["license_code"], attribution=ph[0]["attribution"]))
print("candidates", len(cand), "live CC0/CC BY", len(new), "first new index", len(FP))
sheet = Image.new("RGB", (6 * 200, ((len(new) + 5) // 6) * 200), "black")
for k, r in enumerate(new):
    im = Image.open(r["path"]).convert("RGB"); im.thumbnail((196, 196)); sheet.paste(im, ((k % 6) * 200, (k // 6) * 200))
sheet.save("chk_more_pink.png")
json.dump(FP + new, open("data/field_pink.json", "w"), indent=1)
