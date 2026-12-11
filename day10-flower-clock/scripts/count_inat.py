"""Research-grade iNaturalist observation counts for Linnaeus's 43 clock species: all, and annotated flowering.
Run from flower-clock: python3 -I count_inat.py -> data/inat_counts.json (1 request/s)"""
import csv, json, signal, sys, time, urllib.parse, urllib.request
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(600)
def get(params):
    u = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(params)
    r = urllib.request.Request(u, headers={"User-Agent": "flower-clock-research/1.0"})
    time.sleep(1.1)
    return json.load(urllib.request.urlopen(r, timeout=60))
out = {}
for row in csv.DictReader(open("data/linnaeus_1751.csv")):
    n = row["modern_name"]
    base = dict(taxon_name=n, quality_grade="research", per_page=0)
    a = get(base)["total_results"]
    f = get({**base, "term_id": 12, "term_value_id": 13})["total_results"]
    out[n] = dict(row=int(row["row"]), all=a, flowering=f)
    print(f"{row['row']:>2} {n:32s} {a:>8} {f:>7} {row['time_text']}", flush=True)
json.dump(out, open("data/inat_counts.json", "w"), indent=1)
