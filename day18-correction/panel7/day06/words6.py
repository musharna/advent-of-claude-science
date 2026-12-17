# Day 6 word lists (panel7 PREREG addendum 2026-12-16 23:08), fixed before scoring.
import pandas as pd

D6 = "/home/mjarnold/advent-work/mimics/panel7/day06"
INSECT = ["bee", "wasp", "fly", "insect"]
PUBLISHED_INSECT = ["bee", "wasp", "fly"]


def a(w):
    return ("an " if w[0].lower() in "aeiou" else "a ") + w


def levels(taxa):
    common = (
        pd.read_csv(f"{D6}/inat_names.csv")
        .fillna("")
        .set_index("taxon")
        .common.to_dict()
    )
    oph = {t: t.startswith("Ophrys") for t in taxa}
    group = {t: "bee orchid" if oph[t] else "orchid" for t in taxa}
    return {
        "original": dict.fromkeys(taxa, "flower"),
        "family": dict.fromkeys(taxa, "orchid"),
        "group": group,
        "common": {t: (common[t].lower() or group[t]) for t in taxa},
        "genus": {t: t.split()[0] for t in taxa},
        "kingdom": dict.fromkeys(taxa, "plant"),
    }
