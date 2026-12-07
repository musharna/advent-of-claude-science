"""Family for each FReD genus from the GBIF backbone (species/match, rank GENUS, plants only), 1 s apart.
Input: raw/fred/records.csv. Output: raw/fred/families.csv (genus, family, match). Usage: python fred_families.py"""
import csv
import json
import time
import urllib.parse
import urllib.request

genera = sorted({r["genus"].strip() for r in csv.DictReader(open("raw/fred/records.csv")) if r["genus"].strip()})
out = []
for g in genera:
    q = urllib.parse.urlencode({"name": g, "rank": "GENUS", "kingdom": "Plantae"})
    try:
        j = json.load(urllib.request.urlopen(f"https://api.gbif.org/v1/species/match?{q}", timeout=30))
        out.append((g, j.get("family", ""), j.get("matchType", "")))
    except Exception as e:
        out.append((g, "", "error " + repr(e)))
    time.sleep(1)
with open("raw/fred/families.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["genus", "family", "match"])
    w.writerows(out)
print(len(out), "genera;", sum(1 for o in out if o[1]), "with a family")
