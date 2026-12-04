"""Pick, per species, the confirmed form photo + the openly licensed photo at the median model score (typical), fetch iNat credits."""

import csv
import json
import re
import signal
import sys
import time
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(180)
SP = [
    "Calopogon tuberosus",
    "Disa racemosa",
    "Serapias cordigera",
    "Orchis sitiaca",
    "Caladenia quadrifaria",
    "Eulophia hians",
    "Disa oreophila",
    "Serapias lingua",
]
conf = {
    r["binomial"]: r
    for r in csv.DictReader(
        open("/home/mjarnold/collect/alba_2026-11/out/confirmed_forms.csv")
    )
}
OPEN = ("cc0", "cc-by", "cc-by-sa")
pairs = []
for sp in SP:
    S = list(csv.DictReader(open(f"scores_{sp.replace(' ', '_')}.csv")))
    form = [r for r in S if r["local_path"].endswith("/" + conf[sp]["file"])]
    assert len(form) == 1, (sp, len(form))
    op = [r for r in S if r["license"] in OPEN and r is not form[0]]
    pairs.append(
        dict(
            species=sp,
            typical=op[len(op) // 2],
            form=form[0],
            form_pct=(S.index(form[0]) + 0.5) / len(S),
        )
    )


def credit(r):
    o, k = r["source_id"].split("_")
    q = urllib.request.Request(
        f"https://api.inaturalist.org/v1/observations/{o}",
        headers={"User-Agent": "advent-credits/1.0"},
    )
    ph = json.load(urllib.request.urlopen(q, timeout=30))["results"][0]["photos"][
        int(k)
    ]
    time.sleep(1.5)
    pid = lambda u: re.search(r"/photos/(\d+)/", u).group(1)
    live = ph.get("license_code")
    assert pid(ph["url"]) == pid(r["url"]) and live in OPEN, (r, ph)
    return dict(
        r,
        license_live=live,
        attribution=ph["attribution"],
        observation=f"https://www.inaturalist.org/observations/{o}",
    )


for p in pairs:
    p["typical"], p["form"] = credit(p["typical"]), credit(p["form"])
    print(
        p["species"],
        "form pct",
        round(p["form_pct"], 3),
        "|",
        p["typical"]["attribution"],
        "|",
        p["form"]["attribution"],
    )
json.dump(pairs, open("catalog_pairs.json", "w"), indent=1)
