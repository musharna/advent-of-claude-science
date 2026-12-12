"""Form labels for the confirmation set (CAOB podium captions + Smithsonian Gardens records + AOS OrchidPro awards). U2/U2b vocabulary: the
regexes, norm() and cultivar_keys() are exec'd unchanged from label.py / label_U2b.py. Spelling-only pre-normalization
is added for caption variants U2's regexes miss (s/alba, caerulea, werkauserii). Carlos Gomes 2005 terms (refs/) are
kept in a separate column (intermedia aquinii and flamea stay apart there). Nothing is guessed: crosses, two classes
on one axis, and leftover words are flagged.
Usage: python3 scripts/label_confirm.py  (writes data/confirm/labels.tsv, data/confirm/unmapped.tsv)"""

import collections
import csv
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ns = {}
src = open(f"{ROOT}/scripts/label_U2b.py").read().split("rows, why, seen = ")[0]
ns["__file__"] = f"{ROOT}/scripts/label_U2b.py"
exec(src, ns)
AXES, INTER2, norm, cultivar_keys, axis_labels = (
    ns["AXES"],
    ns["INTER2"],
    ns["norm"],
    ns["cultivar_keys"],
    ns["ns"]["axis_labels"],  # label.py function, via label_U2b.py's namespace
)
AX = {"purpurata": AXES, "intermedia": INTER2}
AXN = {
    "purpurata": ["lipcolor", "petal", "lippattern"],
    "intermedia": ["icolor", "ipattern"],
}

# Carlos Gomes 2005 terms (refs/carlos_gomes_2005_*.txt), with the synonyms U2 already maps to the same class
CG = {
    "purpurata": {
        "tipo": r"\btipo\b|\btypica?\b",
        "ardosia": r"\bardosia\b|\bcoerulea\b|werkhauseri",
        "carnea": r"\bcarnea\b",
        "canhanduba": r"canhanduba",
        "roxo-violeta": r"roxo[- ]?violeta|\baco\b|\bschusteriana\b",
        "roxo-bispo": r"roxo[- ]?bispo|santo[- ]?bispo",
        "semi-alba": r"semi[- ]?alba",
        "suave": r"\bsuave\b|suavissima",
        "russeliana": r"russell?iana|\bdelicata\b",
        "vinicolor": r"\bvinicolor\b",
        "alba": r"(?<!semi-)(?<!semi)\balba\b",
        "concolor": r"\bconcolor\b",
        "rubra": r"\brubra\b",
        "sanguinea": r"\bsangu?inea\b",
        "anelata": r"\banell?ata\b",
        "argolao": r"\bargolao\b",
        "aurea": r"\baurea\b",
        "mandayana": r"mand?a(i|y)ana",
        "marginata": r"\bmarginata\b",
        "multiforme": r"multiforme",
        "oculata": r"\boculata\b",
        "regina": r"\breginae?\b",
        "schroederae": r"schroeder",
        "atro": r"\batro\b",
        "flamea": r"\bflamm?ea\b",
        "striata": r"\bs?triata\b|\bestriata\b",
        "venosa": r"\bvenosa\b",
    },
    "intermedia": {
        "pelorica": r"peloric|trilabel",
        "aquinii": r"aquin",
        "flamea": r"\bflamm?ea\b",
        "bergeriana": r"bergerian",
        "albescens": r"albescens",
        "puntata": r"pun[c]?tata",
        "maculata": r"maculata",
        "orlata": r"\borlata\b",
        "marginata": r"\bmarginata\b",
        "multiforme": r"multiforme",
        "oculata": r"\boculata\b",
        "pseudo-tipo": r"pseudo[- ]?tipo",
        "striata": r"\bs?triata\b|\bestriata\b",
        "venosa": r"\bvenosa\b",
        "tipo": r"(?<!pseudo-)(?<!pseudo)\btipo\b",
        "bordo": r"\bbordo\b",
        "cerulea": r"\bcoerulea\b",
        "fresina": r"fre[sz]ina",
        "lilasina": r"lilasina",
        "roxo-bispo": r"roxo[- ]?bispo",
        "semi-alba": r"semi[- ]?alba",
        "vinicolor": r"\bvinicolor\b",
        "alba": r"(?<!semi-)(?<!semi)\balba\b",
        "concolor": r"\bconcolor\b",
        "rubra": r"\brubra\b",
        "sanguinea": r"\bsangu?inea\b",
        "amethystina": r"amethyst",
    },
}
# species: generous on misspellings; intermedia needs Cattleya/Laelia/Sophronitis or no genus before it
SP_PURP = r"\bp[uo]rp[uo]r+[a-z]*t+a\b|\bpurpurada\b"
SP_INT = r"\binte?rme?d[ie]?[iy]?a\b"
GENUS_INT = (
    r"(c?attleya|cat|laelia|sophronitis|hadrolaelia|brasilaelia|\bc|\bl|\bs)\.?\s*$"
)
CROSS = r"\s[x×]\s|×|\bhybrid|\bhib\b"
OTHER_GENUS = (
    r"\b(lc|blc|slc|bc|rlc|rl|ctt|sc|pot|lctt|bl|c\.?\s*walkeriana|c\.?\s*labiata)\b\.?"
)
STOP = (
    r"\b(cattleya|cat|laelia|sophronitis|hadrolaelia|brasilaelia|c|l|s|purpurata|intermedia|var|fma|forma|f|h\.?f|fm|v|x|e|"
    r"and|e\.|do|da|de|cv|clone|sp|ssp|subsp|semi)\b"
)


def prenorm(t):
    # U2 norm() zips 15 accented chars onto 16 targets, so ú->o and ç->u ("aço" -> "auo"); fix those two first
    t = norm(
        (t or "")
        .replace("ç", "c")
        .replace("Ç", "C")
        .replace("ú", "u")
        .replace("Ú", "U")
    )
    t = re.sub(r"\bs\s*[-/.]\s*alba\b|\bsemi\s+alba\b|\bsemialba\b", " semi-alba ", t)
    t = re.sub(r"\bc[ao]?e?rul[e]?a\b|\bcaerulea\b", " coerulea ", t)
    t = re.sub(r"\bwer[ck]{1,2}h?a?e?u?s+e?r?i+\b", " werkhauseri ", t)
    t = re.sub(r"\bfl[aâ]m+e?a\b", " flamea ", t)
    t = re.sub(
        r"(\w)['’]s\b", r"\1s", t
    )  # possessive inside a clone name ('Harford's Blush')
    t = re.sub(r"[`´''\"“”‘’]", "'", t)
    return " ".join(t.split())


def species_of(t):
    if re.search(SP_PURP, t):
        return "purpurata"
    m = re.search(SP_INT, t)
    if m and (re.search(GENUS_INT, t[: m.start()]) or not t[: m.start()].strip()):
        return "intermedia"
    return ""


def parse(caption, sp):
    t = prenorm(caption)
    out = dict(cross=0, other_genus=0)
    outside = re.sub(
        r"\([^)]*\)", " ", t
    )  # SI writes the parent cross of a labeled seedling in parentheses
    if re.search(CROSS, outside):
        out["cross"] = 1
    if (
        re.search(OTHER_GENUS, t)
        or len(
            set(
                re.findall(
                    r"\b(purpurata|intermedia|walkeriana|labiata|tigrina|"
                    r"warneri|lobata|crispa|perrinii|tenebrosa)\b",
                    t,
                )
            )
        )
        > 1
    ):
        out["other_genus"] = 1
    lab = axis_labels(outside, AX[sp])
    for ax in AXN[sp]:
        out[ax] = "|".join(lab.get(ax, []))
    cg = [k for k, rx in CG[sp].items() if re.search(rx, outside)]
    if sp == "purpurata" and "semi-alba" in cg and "alba" in cg:
        cg.remove("alba")
    out["cg_forms"] = "|".join(cg)
    # clone = quoted strings that are not just form words (U2b cultivar_keys); raw kept
    raw_q = re.findall(
        r"'+([^']{2,40})'+", outside
    )  # parents in parentheses are not the clone
    keys = cultivar_keys("'" + "' '".join(raw_q) + "'") if raw_q else []
    out["clone_raw"] = " | ".join(q.strip() for q in raw_q if cultivar_keys(f"'{q}'"))
    out["clone_key"] = "|".join(keys)
    # residual words: not species/genus/connector, not a matched form or CG term, not inside a clone quote
    res = re.sub(r"'+[^']{2,40}'+", " ", outside)
    res = re.sub(r"aquin[a-z]*", " ", res)  # U2 regex "aquin" would leave "ii"
    for d in (AX[sp],):
        for cl in d.values():
            for rx in cl.values():
                res = re.sub(r"[a-z]*(?:" + rx + r")[a-z]*", " ", res)  # whole word
    for rx in CG[sp].values():
        res = re.sub(r"[a-z]*(?:" + rx + r")[a-z]*", " ", res)  # whole word
    res = re.sub(SP_PURP + "|" + SP_INT, " ", res)
    res = re.sub(r"[^a-z0-9 ]", " ", res)
    res = re.sub(STOP, " ", res)
    res = " ".join(w for w in res.split() if len(re.sub(r"[^a-z]", "", w)) >= 2)
    out["unmapped"] = res
    n_ax = sum(1 for ax in AXN[sp] if out[ax])
    multi = [ax for ax in AXN[sp] if "|" in out[ax]]
    if out["cross"] or out["other_genus"]:
        st = "cross_or_hybrid"
    elif multi:
        st = "ambiguous:" + ",".join(multi)
    elif n_ax and res:
        st = "mapped+leftover"
    elif n_ax:
        st = "ok"
    elif cg:
        st = "cg_only"
    elif res:
        st = "unmapped"
    else:
        st = "no_form"
    out["label_status"] = st
    return out


def placing(s):
    m = re.search(r"(\d)\s*[ºo°]\s*lugar", norm(s))
    return m.group(1) if m else ""


def exkey(s):
    return " ".join(re.sub(r"[^a-z ]", " ", norm(s)).split())


if __name__ == "__main__":
    rows = []
    IMG = "/mnt/c/advent-bulk/purpurata"
    for r in csv.DictReader(open(f"{ROOT}/data/caob/captions.tsv"), delimiter="\t"):
        cap = r["taxon"] or r["alt"]
        sp = species_of(prenorm(cap))
        if not sp:
            continue
        ext = os.path.splitext(r["photo_url"].split("?")[0])[1].lower() or ".jpg"
        path = f"{IMG}/caob/{r['show_kind']}{r['show_id']}_{int(r['idx']):02d}{ext}"
        p = parse(cap, sp)
        plant = (
            f"clone:{sp}:{p['clone_key'].split('|')[0]}"
            if p["clone_key"]
            else f"exh:{sp}:{exkey(r['exhibitor'])}:{p['cg_forms'] or p['unmapped'] or 'noform'}"
        )
        rows.append(
            dict(
                photo_id=f"caob_{r['show_kind']}{r['show_id']}_{int(r['idx']):02d}",
                source="caob",
                path=path if os.path.exists(path) else "",
                taxon=sp,
                raw_caption=cap,
                exhibitor_or_accession=r["exhibitor"].strip(),
                city=r["city"].strip(),
                plant_id=plant,
                show=r["show"],
                show_date=r["show_date"],
                category_placing=r["category_placing"],
                placing=placing(r["category_placing"]),
                license="CAOB, all rights reserved (analysis only)",
                url=r["photo_url"],
                **p,
            )
        )
    for r in csv.DictReader(
        open(f"{ROOT}/data/smithsonian/records.tsv"), delimiter="\t"
    ):
        if not r["media_id"]:
            continue
        sp = r["species"]
        p = parse(r["title"], sp)
        rows.append(
            dict(
                photo_id=f"si_{r['media_id']}",
                source="smithsonian",
                path=r["path"],
                taxon=sp,
                raw_caption=r["title"],
                exhibitor_or_accession=r["accession"],
                city="",
                plant_id=f"si:{r['accession']}",
                show="Smithsonian Gardens orchid collection",
                show_date="",
                category_placing="",
                placing="",
                license=f"{r['media_license'] or r['rights']} (Smithsonian Open Access)",
                url=f"https://collections.si.edu/search/detail/{r['record_id']}",
                **p,
            )
            | ({"label_status": "image_unavailable"} if r["unavailable"] == "1" else {})
        )
    # AOS OrchidPro awards (data/aos/records.tsv, scripts/crawl_aos.py): the judged form is in the epithet's
    # parentheses ("purpurata (Flamea)"); parse() drops parentheses, so they become plain words. One row per photo.
    for r in csv.DictReader(open(f"{ROOT}/data/aos/records.tsv"), delimiter="\t"):
        sp = r["Epithet"].split()[0]
        cap = f"Cattleya {r['Epithet'].replace('(', ' ').replace(')', ' ')} '{r['CultivarName'].strip()}'"
        # labels from the judged epithet only (a clone named 'Rubra' is not a form call); clone keys from the cultivar
        p = parse(cap.split("'")[0], sp) | {k: v for k, v in parse(cap, sp).items() if k in ("clone_raw", "clone_key")}
        m, d, y = r["EventDateString"].split("/")
        for im in filter(None, r["images"].split(";")):
            rows.append(
                dict(
                    photo_id=f"aos_{os.path.splitext(im)[0]}",
                    source="aos",
                    path=f"{IMG}/aos/{im}",
                    taxon=sp,
                    raw_caption=cap,
                    exhibitor_or_accession=" & ".join(filter(None, [r["Exhibitor1"], r["Exhibitor2"]])),
                    city="",
                    plant_id=f"clone:{sp}:{p['clone_key'].split('|')[0]}" if p["clone_key"] else f"aos:{r['AwardID']}",
                    show=r["EventName"],
                    show_date=f"{y}-{m}-{d}",
                    category_placing=f"{r['AwardTypeCode']} {r['Score']}",
                    placing="",
                    license="AOS OrchidPro, all rights reserved (analysis only)",
                    url=f"https://op.aos.org/award/index/{r['AwardID']}",
                    **p,
                )
            )
    # exhibitor spelling variants ('Lani Marta D. de Morais' / 'Lani Marta Donadon de Moraes') -> one canonical key:
    # same first name and similar last name, or whole-name ratio >= 0.85. Over-merging only undercounts plants.
    import difflib

    def core(k):
        return [
            w
            for w in k.split()
            if w not in ("da", "de", "do", "dos", "das", "e") and len(w) > 1
        ]

    keys = sorted(
        {r["plant_id"].split(":")[2] for r in rows if r["plant_id"].startswith("exh:")}
    )
    canon = {}
    for k in keys:
        ck = core(k)
        for c in set(canon.values()):
            cc = core(c)
            if (
                ck
                and cc
                and (
                    (
                        ck[0] == cc[0]
                        and difflib.SequenceMatcher(None, ck[-1], cc[-1]).ratio() >= 0.8
                    )
                    or difflib.SequenceMatcher(None, " ".join(ck), " ".join(cc)).ratio()
                    >= 0.85
                )
            ):
                canon[k] = c
                break
        else:
            canon[k] = k
    merged = {k: c for k, c in canon.items() if k != c}
    print("exhibitor merges:", merged)
    for r in rows:
        if r["plant_id"].startswith("exh:"):
            a = r["plant_id"].split(":")
            a[2] = canon[a[2]]
            r["plant_id"] = ":".join(a)
    F = [
        "photo_id",
        "source",
        "path",
        "taxon",
        "label_status",
        "lipcolor",
        "petal",
        "lippattern",
        "icolor",
        "ipattern",
        "cg_forms",
        "unmapped",
        "raw_caption",
        "clone_raw",
        "clone_key",
        "exhibitor_or_accession",
        "city",
        "plant_id",
        "show",
        "show_date",
        "category_placing",
        "placing",
        "license",
        "cross",
        "other_genus",
        "url",
    ]
    os.makedirs(f"{ROOT}/data/confirm", exist_ok=True)
    with open(f"{ROOT}/data/confirm/labels.tsv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=F, delimiter="\t", restval="")
        w.writeheader()
        w.writerows(rows)
    print("rows:", collections.Counter((r["source"], r["taxon"]) for r in rows))
    print("status:", collections.Counter((r["taxon"], r["label_status"]) for r in rows))
    um = collections.Counter(r["unmapped"] for r in rows if r["unmapped"])
    with open(f"{ROOT}/data/confirm/unmapped.tsv", "w") as f:
        f.write("n\tunmapped_words\texample_caption\n")
        for s, n in um.most_common():
            ex = next(r["raw_caption"] for r in rows if r["unmapped"] == s)
            f.write(f"{n}\t{s}\t{ex}\n")
    print("top unmapped:", um.most_common(20))
