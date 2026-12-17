"""Census by color class from data/aos_all_species.json, using every color or pattern word seen in AOS species
epithets (vocabulary listed by census_all.py). Writes data/census_lexicon.json."""
import collections, json, re
C = {}
def put(cls, *ws):
    for w in ws: C[w] = cls
put("alba", "alba", "album", "albinum", "albina", "virginalis", "white", "albiflorum", "albescens")
put("semialba", "semi-alba", "semialba")
put("coerulea", "coerulea", "caerulea", "werkhauseri", "cyanochila")
put("flammea", "flamea", "flammea")
put("yellow", "aureum", "aurea", "flavum", "flava", "xanthina", "yellow", "citrinum", "sulphurea", "lutea",
    "alboflavum", "albidoflavum", "ochracea")
put("green", "alboviride", "green", "virens", "viridis")
put("pink", "pink", "rosea", "carnea", "rubescens")
put("rubra", "rubra", "purpurea", "sanguinea")
put("dark", "nigroviolacea", "nigrescens", "vinicolor")
put("concolor", "concolor")
put("delicata", "delicata")
put("suave", "suavis", "suave")
put("pattern", "striata", "aquinii", "orlata", "oculata", "oculatum", "punctata", "lineata", "venosa", "marginata",
    "werkhauseri-striata", "aquinii-orlata")
put("multi", "flamea-rubra", "sanguinea-flamea")  # two classes in one word: excluded
rows = json.load(open("data/aos_all_species.json"))
cnt = collections.defaultdict(lambda: collections.defaultdict(int))
plain = collections.Counter()
for r in rows.values():
    ep = (r["Epithet"] or "").strip()
    if r["Hybrid"] or not ep or not r["HasImages"]:
        continue
    ws = re.findall(r"[a-z][a-z\-]+", ep.lower())
    sp = f"{r['Genus']} {ws[0]}"
    cls = {C[w] for w in ws[1:] if w in C}
    if not cls:
        if len(ws) == 1:
            plain[sp] += 1
        continue
    if len(cls) == 1 and "multi" not in cls:
        cnt[sp][cls.pop()] += 1
json.dump({k: dict(v) for k, v in cnt.items()}, open("data/census_lexicon.json", "w"), indent=1)
ok = {sp: {c: n for c, n in d.items() if n >= 5} for sp, d in cnt.items()}
two = {sp: d for sp, d in ok.items() if len(d) >= 2}
one = {sp: d for sp, d in ok.items() if len(d) == 1}
print("species with any color form:", len(cnt), "| >=2 forms at >=5:", len(two), "| 1 form at >=5:", len(one))
print("eligible by genus:", dict(collections.Counter(s.split()[0] for s in two).most_common()))
for sp in sorted(two, key=lambda k: -sum(two[k].values())):
    print(f"  {sp:30s} {two[sp]}  (plain {plain[sp]})")
print("one form at >=5 (form vs plain possible):")
for sp in sorted(one, key=lambda k: -sum(one[k].values())):
    print(f"  {sp:30s} {one[sp]}  plain {plain[sp]}")
