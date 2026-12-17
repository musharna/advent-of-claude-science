"""Word-list-free census: every AOS species award (empty BasicSearch, paged, 3-5 s apart; no photos). The form name is
whatever follows the species epithet: '(Coerulea)', 'f. coerulea', 'fma. coerulea', 'var. coerulea'.
Writes data/aos_all_species.json (raw rows, trimmed) and data/census_all.json (species -> form -> [awards, w/ photo])."""

import collections
import json
import os
import random
import re
import signal
import sys
import time

sys.path.insert(0, os.path.expanduser("~/advent-work/purpurata-forms/scripts"))
import aos_client as a

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
KEEP = [
    "AwardID",
    "Genus",
    "Epithet",
    "CultivarName",
    "Hybrid",
    "HasImages",
    "AwardName",
    "EventDate",
]
raw = "data/aos_all_species.json"
if os.path.exists(raw):
    rows = json.load(open(raw))
else:
    s, rows, page = a.session(), {}, 1
    while True:
        time.sleep(random.uniform(3, 5))
        j = a.basic_search(s, "", page=page, size=500)
        d, tot = j["Data"]["Data"], j["Data"]["Total"]
        for r in d:
            rows[r["AwardID"]] = {k: r.get(k) for k in KEEP}
        print("page", page, len(d), "rows so far", len(rows), "of", tot, flush=True)
        if page * 500 >= tot or not d:
            break
        page += 1
    assert len(rows) >= 0.99 * tot, (len(rows), tot)
    json.dump(rows, open(raw, "w"))
    rows = json.loads(json.dumps(rows))


def form_of(ep):
    ep = ep.strip()
    m = re.match(r"^(\S+)\s*(.*)$", ep)
    sp, rest = m.group(1).lower(), m.group(2).strip()
    rest = re.sub(r"^\((.*)\)$", r"\1", rest)
    rest = re.sub(r"^(fma?\.?|f\.|var\.|forma)\s+", "", rest, flags=re.IGNORECASE)
    return sp, rest.lower().strip(" ()")


cnt = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for r in rows.values():
    if r["Hybrid"] or not (r["Epithet"] or "").strip():
        continue
    sp, form = form_of(r["Epithet"])
    key = f"{r['Genus']} {sp}"
    cnt[key][form or "(none)"][0] += 1
    cnt[key][form or "(none)"][1] += bool(r["HasImages"])
json.dump(
    {k: dict(v) for k, v in cnt.items()}, open("data/census_all.json", "w"), indent=1
)
words = collections.Counter()
for sp, d in cnt.items():
    for f, v in d.items():
        if f != "(none)":
            words[f] += v[1]
print(
    len(rows),
    "species awards;",
    sum(1 for d in cnt.values() if len(d) > 1),
    "species with any named form",
)
print("top form names (awards with photos):", words.most_common(80))
