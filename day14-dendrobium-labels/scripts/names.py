# Map panel and label epithets to GBIF backbone accepted names, and list "linked" pairs (one name's GBIF synonyms
# include an infraspecific name under the other species). In: results/panel_clean.tsv, data/full_runs.tsv.
# Out: data/names.tsv (epithet, accepted, status), data/linked.tsv. Run: python -I scripts/names.py (network, 1 req/s)
import datetime
import json
import time
import urllib.parse
import urllib.request

D = "/home/mjarnold/advent-work/dend-identity"
API = "https://api.gbif.org/v1/species"
AMBIGUOUS = {"candidum"}  # GBIF: moniliforme; Chinese usage: officinale (PREREG)


def get(url):
    time.sleep(1)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def match(name):
    # exact GBIF match; a homonym is resolved only if every exact alternative accepted in Dendrobium agrees
    q = urllib.parse.urlencode({"name": name, "kingdom": "Plantae", "strict": "true", "verbose": "true"})
    m = get(f"{API}/match?{q}")
    if m.get("matchType") != "EXACT":
        alt = {
            (x.get("species"), x.get("speciesKey"))
            for x in m.get("alternatives", [])
            if x.get("matchType") == "EXACT" and x.get("genus") == "Dendrobium"
        }
        if len(alt) == 1:
            sp, key = alt.pop()
            m = dict(m, species=sp, speciesKey=key, matchType="EXACT", status="HOMONYM_RESOLVED")
    return m


eps = {l.split("\t")[1] for l in open(f"{D}/results/panel_clean.tsv").read().splitlines()[1:]}
for l in open(f"{D}/data/full_runs.tsv").read().splitlines()[1:]:
    w = l.split("\t")[1].split()
    if len(w) == 2 and w[0] == "Dendrobium":
        eps.add(w[1])
eps.discard("sp.")
acc, keys = {}, {}
with open(f"{D}/data/names.tsv", "w") as o:
    o.write(f"# GBIF backbone, fetched {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n")
    o.write("epithet\taccepted\tstatus\tmatch\n")
    for e in sorted(eps):
        m = match(f"Dendrobium {e}")
        a = m.get("species") if m.get("matchType") == "EXACT" else None
        if e in AMBIGUOUS:
            a = "AMBIGUOUS"
        elif a is None:
            a = f"Dendrobium {e}"  # no exact GBIF match: keep the name as given
        acc[e] = a
        keys.setdefault(a, m.get("speciesKey"))
        o.write(f"{e}\t{a}\t{m.get('status')}\t{m.get('matchType')}\n")
# linked pairs: an infraspecific synonym of accepted A whose binomial maps to accepted B
binom = {}
linked = set()
for a, k in keys.items():
    if not k or a == "AMBIGUOUS":
        continue
    for s in get(f"{API}/{k}/synonyms?limit=1000")["results"]:
        if s.get("rank") not in ("VARIETY", "SUBSPECIES", "FORM"):
            continue
        b = " ".join(s["canonicalName"].split()[:2])
        if b not in binom:
            m = match(b)
            binom[b] = m.get("species") if m.get("matchType") == "EXACT" else None
        if binom[b] and binom[b] != a:
            linked.add(tuple(sorted((a, binom[b]))) + (s["scientificName"],))
with open(f"{D}/data/linked.tsv", "w") as o:
    o.write("name_a\tname_b\tvia\n")
    for x in sorted(linked):
        o.write("\t".join(x) + "\n")
print(len(acc), "epithets;", len(set(acc.values())), "accepted;", len(linked), "linked pairs")
