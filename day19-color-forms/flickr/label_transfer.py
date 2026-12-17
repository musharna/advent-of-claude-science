"""Grower form labels for photos of OTHER species (transfer test), parsed from Flickr titles.
Title must name the queried species' epithet and no other Cattleya/Laelia/Phalaenopsis epithet; hybrids dropped.
A photo with no form word at all is a "plain" (typical) row. Output one row per photo (deduped by Flickr id).
Usage: python3 transfer/label_transfer.py transfer/data/flickr_raw.jsonl transfer/data/labels.csv"""

import collections
import csv
import html
import json
import re
import sys
import unicodedata

FORMS = {  # transfer form -> regex (lowercase, accents stripped); maps to purpurata/intermedia training classes
    "coerulea": r"werc?kh(a|ae)user?i+|\bco?erulea\b|\bcaerulea\b|\bcerulea\b|\bardosia\b|\bazul",
    "semialba": r"semi[- ]?alba|\bs/alba\b|\bs/a\b",
    "alba": r"\balba\b",
    "flammea": r"\bflamm?ea\b",
    "striata": r"\bs?triata\b|\bestriata\b",
    "rubra": r"\brubra\b",
    "sanguinea": r"\bsangu?inea\b",
    "carnea": r"\bcarnea\b",
    "concolor": r"\bconcolor\b",
    "suave": r"\bsuave\b",
    "vinicolor": r"\bvinicolor\b",
    "tipo": r"\btipo\b|\btypica?\b",
}
# any other form-like word: such photos are neither a tested form nor "plain"
OTHER_FORM = (
    r"\b(var|fma?|forma)\b|\bv\.\s|amesiana|rosea|perola|aurea|flava|orlata|aquinii|oculata|marginata|"
    r"anell?ata|delicata|venosa|splash|picotee|peloric|indigo|blue|white|pink|red|yellow|\bxanth|bicolor|"
    r"tricolor|alba|purpurea|atro|nigra|lilacina|amethyst|violacea|\bsuperba|\bgrandiflora"
)
HYB = (
    r"\sx\s|×|\bhybrid|\bhib|\blc\.|\bblc\b|\bslc\b|\bbc\.|\brlc\b|laeliocattleya|brassolaelio|sophrolaelio|"
    r"\bgrex\b|\bseedling\b|\bmericlon|\bpot\.|\bpotinara"
)
ILLUS = r"\billustrat|\bplate\b|\bdrawing|\bpainting|\blindenia\b|\breichenbachia\b|\bstamp\b|flore des serres|lithograph|botanical (art|print)"
EPITHETS = ["walkeriana", "labiata", "warneri", "trianae", "trianaei", "mossiae", "lueddemanniana", "jenmanii", "gaskelliana", "percivaliana", "schroederae", "mendelii", "quadricolor", "dowiana", "warscewiczii", "maxima", "nobilior", "loddigesii", "harrisoniana", "amethystoglossa", "guttata", "leopoldii", "bicolor", "schilleriana", "aclandiae", "forbesii", "granulosa", "violacea", "lobata", "crispa", "tenebrosa", "jongheana", "perrinii", "sincorana", "anceps", "coccinea", "bellina", "pulcherrima", "equestris", "purpurata", "intermedia"]


def norm(s):
    s = unicodedata.normalize("NFKD", html.unescape(s or "").lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


def species_of(q):
    ep = q.split()[-1]
    sp = {"trianaei": "trianae", "harrisoniana": "harrisoniana"}.get(ep, ep)
    genus = q.split()[0]
    return ("Phalaenopsis " if genus == "phalaenopsis" else "Cattleya ") + sp, ep


rows, why, seen = [], collections.Counter(), set()
for line in open(sys.argv[1]):
    x = json.loads(line)
    if x["id"] in seen:
        why["dup"] += 1
        continue
    t = norm(x.get("title", ""))
    sp, ep = species_of(x["query"])
    if ep not in t:
        why["no_epithet_in_title"] += 1
        continue
    others = [e for e in EPITHETS if e != ep and re.search(r"\b" + e + r"\b", t)]
    if (
        sp == "Cattleya violacea"
        and "phalaenopsis" in t
        or sp == "Phalaenopsis violacea"
        and "cattleya" in t
    ):
        why["genus_clash"] += 1
        continue
    if others:
        why["other_species"] += 1
        continue
    if re.search(HYB, t) or re.search(ILLUS, t):
        why["hybrid_or_illustration"] += 1
        continue
    t2 = re.sub(
        r"\b" + ep + r"\b", " ", t
    )  # epithets like violacea/bicolor are not forms
    hit = [f for f, rx in FORMS.items() if re.search(rx, t2)]
    if "semialba" in hit and "alba" in hit:
        hit.remove("alba")
    t3 = t2
    for rx in FORMS.values():
        t3 = re.sub(rx, " ", t3)
    if len(hit) > 1:
        why["multi_form"] += 1
        continue
    if hit:
        form = hit[0]
    elif re.search(OTHER_FORM, t3):
        why["other_form_word"] += 1
        continue
    else:
        form = "plain"
    if not x.get("url_z"):
        why["no_url"] += 1
        continue
    seen.add(x["id"])
    rows.append(
        dict(
            id=x["id"],
            species=sp,
            form=form,
            owner=x["owner"],
            ownername=x.get("ownername", ""),
            license=x["license"],
            title=x.get("title", ""),
            url=x["url_z"],
            datetaken=x.get("datetaken", ""),
        )
    )
    why["kept_" + ("plain" if form == "plain" else "form")] += 1
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(dict(why))
tab = collections.defaultdict(collections.Counter)
for r in rows:
    tab[r["form"]][r["species"]] += 1
for f in list(FORMS) + ["plain"]:
    print(f, sum(tab[f].values()), tab[f].most_common(8))
