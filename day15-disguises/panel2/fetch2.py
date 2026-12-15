# Photos for the wider mimic screen (panel2.py): iNaturalist research grade, CC0/CC BY, one photo per observation,
# by votes; 60 mimic photos split over its taxa, 20 per relative/target taxon; observations used on Day 6, Day 8 or the
# fixed-model fresh set are skipped. Output: photos/<system>/<role>/<taxon>/<obs>_<photo>.jpg, photos.csv.
import csv, json, os, signal, sys, time, urllib.parse, urllib.request
import pandas as pd
from panel2 import PANEL2
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(4 * 3600)
A = "/home/mjarnold/advent-of-claude-science"
OLD = set()
for f in (f"{A}/day08-mimics/panel/photos.csv", f"{A}/day08-mimics/hoverflies/photos.csv", f"{A}/day06-bee-orchids/photos.csv",
          f"{A}/day06-bee-orchids/heldout.csv", "/home/mjarnold/advent-work/mimics/fixed/photos.csv"):
    OLD |= set(pd.read_csv(f).obs)
API, UA = "https://api.inaturalist.org/v1", {"User-Agent": "advent-science-fetch/0.1"}
Q = "quality_grade=research&photo_license=cc0,cc-by&photos=true&order_by=votes&per_page=200"


def get(url):
    for k in range(5):
        try:
            time.sleep(1.1)
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception as e:
            sys.stderr.write(f"retry {k} {url[:90]} {e}\n"); time.sleep(10 * (k + 1))
    raise RuntimeError(url)


rows, seen, tax = [], set(), {}
for system, p in PANEL2.items():
    for role in ("mimic", "relative", "target"):
        cap = 60 // len(p[role]) if role == "mimic" else 20
        stage = "&term_id=1&term_value_id=6" if p.get("stage") == "larva" and role != "target" else ""
        for name in p[role]:
            if name not in tax:
                t = [r for r in get(f"{API}/taxa?q={urllib.parse.quote(name)}&per_page=10")["results"] if r["name"] == name]
                if not t:
                    raise SystemExit(f"no iNaturalist taxon named {name}")
                tax[name] = t[0]["id"]
            d = f"photos/{system}/{role}/{name.replace(' ', '_')}"; os.makedirs(d, exist_ok=True); n = 0
            for o in get(f"{API}/observations?taxon_id={tax[name]}&{Q}{stage}")["results"]:
                if n >= cap:
                    break
                if o["id"] in OLD:
                    continue
                ph = next((x for x in o["photos"] if x.get("license_code") in ("cc0", "cc-by")), None)
                if not ph or ph["id"] in seen:
                    continue
                seen.add(ph["id"]); f = f"{d}/{o['id']}_{ph['id']}.jpg"
                if not os.path.exists(f):
                    try:
                        time.sleep(1.0)
                        open(f, "wb").write(urllib.request.urlopen(urllib.request.Request(ph["url"].replace("square", "large"), headers=UA), timeout=60).read())
                    except Exception as e:
                        sys.stderr.write(f"skip {ph['url']} {e}\n"); continue
                rows.append(dict(system=system, role=role, taxon=name, obs=o["id"], photo=ph["id"], file=f, license=ph["license_code"],
                                 credit=ph.get("attribution", ""), species=o["taxon"]["name"], url=f"https://www.inaturalist.org/observations/{o['id']}"))
                n += 1
            print(system, role, name, n, flush=True)
with open("photos.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows), flush=True)
