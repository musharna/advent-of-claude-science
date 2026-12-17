"""Grower color-form labels for round-2 species, parsed from Flickr titles (rules of transfer/label_transfer.py, widened
to every genus and to the color classes of the AOS census). The title must name the species (genus too when another
listed species shares the epithet), no other listed species, and no hybrid/illustration words. No form word = plain.
Usage: python3 label_r2.py data/flickr_raw.jsonl data/labels.csv"""

import collections
import csv
import html
import json
import re
import sys
import unicodedata

FORMS = {  # same classes as census_lexicon.py
    "semialba": r"semi[- ]?alba|\bs/alba\b",
    "alba": r"\balba\b|\balbum\b|\balbin(a|um)\b|\bvirginalis\b|\bwhite\b|\balbiflor\w*|\balbescens\b",
    "coerulea": r"werc?kh(a|ae)user\w*|\bco?erulea\b|\bcaerulea\b|\bcerulea\b|\bardosia\b|\bcyanochila\b",
    "flammea": r"\bflamm?ea\b",
    "yellow": r"\baure(a|um)\b|\bflav(a|um)\b|\bxanth\w*|\byellow\b|\bcitrin\w*|\bsulphure\w*|\blute(a|um)\b|"
    r"\balboflav\w*|\balbidoflav\w*|\bochrace\w*",
    "green": r"\balboviri\w*|\bgreen\b|\bviren\w*|\bviridi\w*",
    "pink": r"\bpink\b|\brose(a|um)\b|\bcarnea\b|\brubescens\b",
    "rubra": r"\brubr(a|um)\b|\bpurpurea\b|\bsangu?inea\b",
    "dark": r"\bnigroviolac\w*|\bnigrescens\b|\bvinicolor\b",
    "concolor": r"\bconcolor\b",
    "delicata": r"\bdelicata\b",
    "suave": r"\bsuav(e|is)\b",
    "pattern": r"\bs?triata\b|\bestriata\b|\baquinii\b|\borlata\b|\boculat\w*|\bpunctata\b|\blineata\b|\bvenosa\b|"
    r"\bmarginata\b",
    "tipo": r"\btipo\b|\btypica?\b",
}
OTHER_FORM = (
    r"\b(var|fma?|forma|subsp|ssp)\b|\bv\.\s|amesiana|perola|anell?ata|splash|picotee|peloric|indigo|blue|\bred\b|"
    r"bicolor|tricolor|\batro|\bnigra|lilacina|amethyst|\bsuperb|\bgrandiflor|sanderae|hyeanum|measuresianum|"
    r"chattaladae|sagarik|variegat|\bform\b"
)
HYB = (
    r"\sx\s|×|\bhybrid|\bhib|\blc\.|\bblc\b|\bslc\b|\bbc\.|\brlc\b|laeliocattleya|brassolaelio|sophrolaelio|"
    r"\bgrex\b|\bseedling\b|\bmericlon|\bpot\.|\bpotinara|\bprimary\b"
)
ILLUS = r"\billustrat|\bplate\b|\bdrawing|\bpainting|\blindenia\b|\breichenbachia\b|\bstamp\b|flore des serres|lithograph|botanical (art|print)"
SYN = {  # Flickr query -> AOS species
    "neofinetia falcata": "Vanda falcata",
    "rhynchostylis coelestis": "Vanda coelestis",
    "cattleya skinneri": "Guarianthe skinneri",
    "encyclia cochleata": "Prosthechea cochleata",
    "ascocentrum ampullaceum": "Vanda ampullacea",
    "dendrobium phalaenopsis": "Dendrobium bigibbum",
    "miltonia roezlii": "Miltoniopsis roezlii",
    "miltonia vexillaria": "Miltoniopsis vexillaria",
    # first-round transfer queries (old flickr_raw.jsonl)
    "laelia tenebrosa": "Cattleya tenebrosa",
    "laelia jongheana": "Cattleya jongheana",
    "laelia perrinii": "Cattleya perrinii",
    "sophronitis coccinea": "Cattleya coccinea",
}
SP = [r["aos_species"] for r in csv.DictReader(open("species.tsv"), delimiter="\t")]
OLD = [
    "walkeriana",
    "labiata",
    "warneri",
    "trianae",
    "mossiae",
    "lueddemanniana",
    "jenmanii",
    "gaskelliana",
    "percivaliana",
    "schroederae",
    "mendelii",
    "quadricolor",
    "dowiana",
    "warscewiczii",
    "maxima",
    "nobilior",
    "loddigesii",
    "harrisoniana",
    "amethystoglossa",
    "guttata",
    "leopoldii",
    "schilleriana",
    "aclandiae",
    "forbesii",
    "granulosa",
    "lobata",
    "crispa",
    "tenebrosa",
    "jongheana",
    "perrinii",
    "sincorana",
    "anceps",
    "bellina",
    "pulcherrima",
    "equestris",
    "purpurata",
    "intermedia",
]
NAMES = {}  # epithet -> genera (AOS names + synonyms), to decide when the genus must be in the title
for s in SP + [q.title() for q in SYN]:
    g, e = s.lower().split()
    NAMES.setdefault(e, set()).add(g)


def norm(s):
    s = unicodedata.normalize("NFKD", html.unescape(s or "").lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


rows, why, seen = [], collections.Counter(), set()
for line in open(sys.argv[1]):
    x = json.loads(line)
    q = x["query"]
    sp = SYN.get(q, q.split()[0].title() + " " + q.split()[1])
    if sp not in SP:
        why["query_not_in_species"] += 1
        continue
    if x["id"] in seen:
        why["dup"] += 1
        continue
    t = norm(x.get("title", ""))
    g, ep = q.split()
    if not re.search(r"\b" + re.escape(ep) + r"\b", t):
        why["no_epithet_in_title"] += 1
        continue
    if (
        len(NAMES.get(ep, ())) > 1 or ep in OLD or ep == "phalaenopsis"
    ) and not re.search(r"\b" + g + r"\b", t):
        why["ambiguous_epithet_no_genus"] += 1
        continue
    t2 = re.sub(
        r"\b"
        + re.escape(g)
        + r"\s+"
        + re.escape(ep)
        + r"\b|\b"
        + re.escape(ep)
        + r"\b",
        " ",
        t,
    )
    others = [
        e
        for e in set(NAMES) | set(OLD)
        if e != ep
        and re.search(r"\b" + re.escape(e) + r"\b", t2)
        and not any(re.search(rx, e) for rx in FORMS.values())
    ]
    if others:
        why["other_species"] += 1
        continue
    if re.search(HYB, t) or re.search(ILLUS, t):
        why["hybrid_or_illustration"] += 1
        continue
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
    tab[r["species"]][r["form"]] += 1
for s in sorted(tab):
    print(f"{s:30s}", dict(tab[s].most_common()))
