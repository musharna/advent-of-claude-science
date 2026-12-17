# New seaweed_fish relatives (PREREG.md section 1): R2 kelp/Ecklonia fishes, R0 open-reef fishes; 20 per taxon, iNaturalist
# research grade, CC0/CC BY/CC BY-SA, one photo per observation, by votes, used observations skipped. Output: photos_new.csv.
import csv, os, signal, sys, urllib.parse
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel6")
from common6 import OLD, get
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
SETS = {"R2": ["Hypsypops rubicundus", "Halichoeres californicus", "Notolabrus tetricus", "Atypichthys strigatus"],
        "R0": ["Zanclus cornutus", "Chaetodon lunula", "Pomacanthus imperator", "Thalassoma lunare"]}
API, LIC = "https://api.inaturalist.org/v1", ("cc0", "cc-by", "cc-by-sa")
Q = "quality_grade=research&photo_license=cc0,cc-by,cc-by-sa&photos=true&order_by=votes&per_page=200"
rows, seen = [], set()
for role, names in SETS.items():
    for name in names:
        t = [r for r in get(f"{API}/taxa?q={urllib.parse.quote(name)}&per_page=30")["results"] if r["name"] == name]
        if not t:
            raise SystemExit(f"no iNaturalist taxon named {name}")
        d = f"photos/{role}/{name.replace(' ', '_')}"; os.makedirs(d, exist_ok=True); n = 0
        for o in get(f"{API}/observations?taxon_id={t[0]['id']}&{Q}")["results"]:
            if n >= 20:
                break
            if str(o["id"]) in OLD:
                continue
            ph = next((x for x in o["photos"] if x.get("license_code") in LIC), None)
            if not ph or ph["id"] in seen:
                continue
            seen.add(ph["id"]); f = f"{d}/{o['id']}_{ph['id']}.jpg"
            try:
                open(f, "wb").write(get(ph["url"].replace("square", "large"), raw=True))
            except Exception as e:
                sys.stderr.write(f"skip {ph['url']} {e}\n"); continue
            rows.append(dict(system="seaweed_fish", role=role, taxon=name, obs=o["id"], photo=ph["id"], file=os.path.abspath(f),
                             license=ph["license_code"], credit=ph.get("attribution", ""), species=o["taxon"]["name"],
                             url=f"https://www.inaturalist.org/observations/{o['id']}"))
            n += 1
        print(role, name, n, flush=True)
with open("photos_new.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows), flush=True)
