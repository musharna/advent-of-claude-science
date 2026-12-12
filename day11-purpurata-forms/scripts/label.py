"""Parse grower form names from Flickr titles into three axes (definitions: SCOS 2020 summary of Budny's catalog, see PREREG.md).
Title must name the species; form terms are read from the title only. Hybrids and multi-species titles dropped.
Usage: python3 scripts/label.py data/flickr_raw.jsonl data/labels.csv"""

import collections
import csv
import html
import json
import re
import sys

# axis -> class -> regex (lowercase, accents stripped)
AXES = {
    "lipcolor": {
        "alba": r"\balba\b",
        "semialba": r"semi[- ]?alba",
        "carnea": r"\bcarnea\b",
        "tipo": r"\btipo\b|\btypica?\b",
        "rubra": r"\brubra\b",
        "sanguinea": r"\bsangu?inea\b",
        "vinicolor": r"\bvinicolor\b",
        "slate": r"werc?kh(a|ae)user?i+|\bco?erulea\b|\bcerulea\b|\bardosia\b",  # werkhaeuseri / coerulea / ardosia (slate-blue)
        "roxo": r"\baco\b|roxo[- ]?violeta|\bschusteriana\b",  # roxo-violeta = aco (SCOS); schusteriana placed here by SCOS
        "russelliana": r"russell?iana|\bdelicata\b",
        "rosea": r"\brosea\b",
        "suave": r"\bsuave\b|suavissima",
        "atropurpurea": r"atro[- ]?purpurea",
        "concolor": r"\bconcolor\b",
        "roxobispo": r"roxo[- ]?bispo|santo[- ]?bispo",
    },
    "petal": {
        "flammea": r"\bflamm?ea\b",
        "striata": r"\bs?triata\b|\bestriata\b",
        "venosa": r"\bvenosa\b",
    },
    "lippattern": {
        "anellata": r"\banell?ata\b",
        "oculata": r"\boculata\b",
        "marginata": r"\bmarginata\b",
        "reginae": r"\breginae\b",
        "aurea": r"\baurea\b",
        "mandaiana": r"mand?a(i|y)ana",
        "argolao": r"\bargolao\b",
        "multiforme": r"multiforme",
    },
}
INTER = {
    "lipcolor": {
        "alba": r"\balba\b",
        "coerulea": r"co?erulea|cerulea",
        "tipo": r"\btipo\b|\btypica?\b",
        "aquinii": r"aquin",
        "orlata": r"\borlata\b",
        "marginata": r"marginata",
    }
}
# other genera with a purpurata/intermedia species (found in spot-check: Epipactis purpurata f. rosea, Alpinia purpurata)
NON_CATT = r"lindenia|reichenbachia|\billustrat|\bplate\b|\bdrawing|\bpainting|epipactis|helleborine|stendelwurz|alpinia|ginger|\borchis\b|bletia|dendrobium|stellaria|calathea|zingiber"
HYB = r"\sx\s|×|\bhybrid|\bhib|\blc\.|\bblc\b|\bslc\b|\bbc\.|laeliocattleya|brassolaelio|sophrolaelio|\bgrex\b|\bseedling\b|\bmericlon"
OTHER_SP = r"\b(intermedia|walkeriana|labiata|lobata|tenebrosa|crispa|perrinii|mossiae|warneri|loddigesii|harrisoniae|grandis|xanthina|jongheana|briegeri|purpurata)\b"


def norm(s):
    s = html.unescape(s or "").lower()
    for a, b in zip("áàâãäéêíóôõöúüç", "aaaaaeeiooooouuc"):
        s = s.replace(a, b)
    return s


def axis_labels(t, axes):
    out = {}
    for ax, cl in axes.items():
        hit = [c for c, rx in cl.items() if re.search(rx, t)]
        if ax == "lipcolor" and "semialba" in hit and "alba" in hit:
            hit.remove("alba")
        out[ax] = hit
    return out


rows, why = [], collections.Counter()
seen = set()
for line in open(sys.argv[1]):
    r = json.loads(line)
    if r["id"] in seen:
        continue
    seen.add(r["id"])
    t = norm(r["title"])
    sp = (
        "purpurata"
        if "purpurata" in t
        else "intermedia"
        if re.search(r"\bintermedia\b", t)
        else None
    )
    if sp is None:
        why["no species in title"] += 1
        continue
    if re.search(HYB, t):
        why["hybrid/seedling"] += 1
        continue
    if re.search(NON_CATT, t):
        why["other genus (Epipactis, Alpinia, ...)"] += 1
        continue
    others = set(re.findall(OTHER_SP, t)) - {sp}
    if others:
        why["other species in title"] += 1
        continue
    if sp == "intermedia" and not re.search(r"cattleya|laelia|\bc\.|\bl\.", t):
        why["intermedia w/o genus"] += 1
        continue
    lab = axis_labels(t, AXES if sp == "purpurata" else INTER)
    url = r.get("url_z") or r.get("url_n")
    rows.append(
        dict(
            id=r["id"],
            species=sp,
            owner=r["owner"],
            ownername=r.get("ownername", ""),
            license=r["license"],
            title=r["title"][:200],
            url=url or "",
            datetaken=r.get("datetaken", ""),
            **{ax: "|".join(v) for ax, v in lab.items()},
        )
    )
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(
        f,
        fieldnames=[
            "id",
            "species",
            "owner",
            "ownername",
            "license",
            "title",
            "url",
            "datetaken",
            "lipcolor",
            "petal",
            "lippattern",
        ],
        extrasaction="ignore",
    )
    w.writeheader()
    [w.writerow(x) for x in rows]
print("dropped:", dict(why))
print("kept:", collections.Counter(x["species"] for x in rows))
for sp in ("purpurata", "intermedia"):
    for ax in ("lipcolor", "petal", "lippattern"):
        c, o = collections.Counter(), collections.defaultdict(set)
        for x in rows:
            if x["species"] != sp or not x.get(ax):
                continue
            v = x[ax]
            c[v] += 1
            o[v].add(x["owner"])
        if c:
            print(sp, ax, ", ".join(f"{k} {n}/{len(o[k])}" for k, n in c.most_common()))
