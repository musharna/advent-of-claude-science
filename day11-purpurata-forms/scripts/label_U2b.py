"""U2b labels. Reuses label.py's regexes, norm() and title filters unchanged; adds (1) tag and description label
sources (title > tags > description, first source with a class on that axis wins), (2) tag-named species, (3) two
C. intermedia axes, (4) plant keys: quoted cultivar names (form/genus words removed) and "cultivo <grower>" series stems.
Usage: python3 scripts/label_U2b.py data/labels_U2b.csv data/flickr_raw.jsonl data/flickr_raw_U2b.jsonl"""

import collections
import csv
import json
import re
import sys

ns = {}
exec(open(__file__.replace("label_U2b.py", "label.py")).read().split("rows, why = ")[0], ns)
AXES, INTER, norm, HYB, NON_CATT, OTHER_SP = (ns[k] for k in ("AXES", "INTER", "norm", "HYB", "NON_CATT", "OTHER_SP"))
INTER2 = {
    "icolor": {"alba": INTER["lipcolor"]["alba"], "coerulea": INTER["lipcolor"]["coerulea"],
               "tipo": INTER["lipcolor"]["tipo"], "amethystina": r"amethyst", "vinicolor": r"\bvinicolor\b",
               "suave": r"\bsuave\b|suavissima"},
    # AOS species page (aos.org/explore-orchids/cattleya-alliance/cattleya-intermedia-graham-ex-hook): "the peloric
    # form aquinii (also known as flamea)"; orlata = lip side lobes edged in the midlobe color. Marginata: no source found.
    "ipattern": {"aquinii": INTER["lipcolor"]["aquinii"] + "|" + AXES["petal"]["flammea"],
                 "orlata": INTER["lipcolor"]["orlata"], "marginata": INTER["lipcolor"]["marginata"]},
}
U2AX = {"purpurata": AXES, "intermedia": INTER}  # U2 axes kept for comparability (INTER lipcolor = U2's 6 forms)
ALLRX = [rx for d in (AXES, INTER, INTER2) for cl in d.values() for rx in cl.values()]
GENERIC = r"\b(cattleya|laelia|sophronitis|purpurata|intermedia|var|fma|forma|f|x|am|aos|hcc|fcc|jc|cbr|ajc|sm|tipo|cultivo|semi)\b"


def labels(s, axes):
    return {ax: v for ax, v in ns["axis_labels"](s, axes).items()}


def cultivar_keys(title):
    out = []
    for c in re.findall(r"['‘’\"“”]([^'‘’\"“”]{3,40})['‘’\"“”]", title):
        c = norm(c)
        for rx in ALLRX:
            c = re.sub(rx, " ", c)
        c = re.sub(GENERIC, " ", c)
        c = re.sub(r"[^a-z0-9 ]", " ", c)
        c = c.replace(" ", "")  # 'crown fox' = 'crownfox'
        if len(re.sub(r"[^a-z]", "", c)) >= 3:
            out.append(c)
    return out


def series_stem(title):
    t = norm(title)
    if "cultivo" not in t:
        return ""
    t = re.sub(r"(\s*[-–(]\s*(foto\s*)?\d+\)?\s*)+$", "", t)
    return " ".join(t.split())


rows, why, seen = [], collections.Counter(), set()
for fn in sys.argv[2:]:
    for line in open(fn):
        r = json.loads(line)
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        t = norm(r["title"])
        tg = norm(r.get("tags", ""))
        d = norm((r.get("description") or {}).get("_content", ""))
        sp = "purpurata" if "purpurata" in t else "intermedia" if re.search(r"\bintermedia\b", t) else None
        spsrc = "title"
        if sp is None:  # tag-named species: exactly one of the two, genus word in tags for intermedia
            hits = {s for s in ("purpurata", "intermedia") if s in tg}
            if len(hits) != 1:
                why["no species in title or tags"] += 1
                continue
            sp, spsrc = hits.pop(), "tags"
            if sp == "intermedia" and not re.search(r"cattleya|laelia", tg):
                why["intermedia w/o genus"] += 1
                continue
            if re.search(HYB, t + " " + tg) or re.search(NON_CATT, t + " " + tg) or re.search(r"hybrid|\bx\b", tg):
                why["hybrid/seedling/other genus (tags)"] += 1
                continue
            if any(o in tg for o in re.search(r"\((.*)\)", OTHER_SP).group(1).split("|") if o != sp) or re.search(OTHER_SP, t):
                why["other species in tags/title"] += 1
                continue
        else:  # U2 title rules, unchanged
            if re.search(HYB, t):
                why["hybrid/seedling"] += 1
                continue
            if re.search(NON_CATT, t):
                why["other genus (Epipactis, Alpinia, ...)"] += 1
                continue
            if set(re.findall(OTHER_SP, t)) - {sp}:
                why["other species in title"] += 1
                continue
            if sp == "intermedia" and not re.search(r"cattleya|laelia|\bc\.|\bl\.", t):
                why["intermedia w/o genus"] += 1
                continue
        axes = dict(U2AX[sp], **(INTER2 if sp == "intermedia" else {}))
        L = [labels(s, axes) for s in (t, tg, d)]
        lab, src = {}, {}
        for ax in axes:
            for k, s in enumerate(("title", "tags", "desc")):
                if L[k][ax]:
                    lab[ax], src[ax] = "|".join(L[k][ax]), s
                    break
            else:
                lab[ax], src[ax] = "", ""
        url = r.get("url_z") or r.get("url_n")
        rows.append(dict(
            id=r["id"], species=sp, owner=r["owner"], ownername=r.get("ownername", ""), license=r["license"],
            title=r["title"][:200], url=url or "", datetaken=r.get("datetaken", ""), spsrc=spsrc,
            cultivar="|".join(cultivar_keys(r["title"])), stem=series_stem(r["title"]),
            query=r.get("query", ""), **lab, **{f"src_{ax}": v for ax, v in src.items()}))
AX_ALL = ["lipcolor", "petal", "lippattern", "icolor", "ipattern"]
FIELDS = ["id", "species", "owner", "ownername", "license", "title", "url", "datetaken", "spsrc", "cultivar", "stem",
          "query"] + AX_ALL + [f"src_{a}" for a in AX_ALL]
with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, restval="")
    w.writeheader()
    [w.writerow(x) for x in rows]
print("dropped:", dict(why))
print("kept:", collections.Counter((x["species"], x["spsrc"]) for x in rows))
for sp in ("purpurata", "intermedia"):
    for ax in AX_ALL:
        c, o = collections.Counter(), collections.defaultdict(set)
        for x in rows:
            if x["species"] != sp or not x.get(ax) or "|" in x[ax]:
                continue
            c[(x[ax], x[f"src_{ax}"])] += 1
            o[x[ax]].add(x["owner"])
        if c:
            tot = collections.Counter()
            for (k, s), n in c.items():
                tot[k] += n
            print(sp, ax, "single-label photos/owners (title/tags/desc):",
                  ", ".join(f"{k} {n}/{len(o[k])} ({c[(k, 'title')]}/{c[(k, 'tags')]}/{c[(k, 'desc')]})" for k, n in tot.most_common()))
