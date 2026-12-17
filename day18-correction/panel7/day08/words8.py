# Day 8 word lists (PREREG.md addendum 2026-12-16 22:16), fixed before scoring. panel8.py = copy of day08 panel/panel.py.
import pandas as pd
from panel8 import PANEL

D8 = "/home/mjarnold/advent-work/mimics/panel7/day08"
SYN = {
    "ant": ["ant", "ants", "worker ant"],
    "wasp": ["wasp", "hornet", "yellowjacket"],
    "flower": ["flower", "blossom", "petals"],
    "mushroom": ["mushroom", "fungus", "toadstool"],
    "coral snake": ["coral snake", "venomous coral snake", "venomous snake"],
    "owl": ["owl", "owl face", "owl eyes"],
}
GROUP = {
    "ant_spider": dict.fromkeys(
        ["Myrmarachne", "Phidippus", "Salticus", "Evarcha", "Plexippus"],
        "jumping spider",
    ),
    "clearwing": {
        **dict.fromkeys(
            ["Sesia", "Synanthedon", "Paranthrene", "Pennisetia"], "clearwing moth"
        ),
        "Pyrausta": "snout moth",
        "Autographa": "owlet moth",
        "Ematurga": "geometer moth",
        "Zygaena": "burnet moth",
    },
    "orchid_mantis": {
        "Hymenopus coronatus": "orchid mantis",
        **dict.fromkeys(
            [
                "Mantis religiosa",
                "Tenodera sinensis",
                "Stagmomantis carolina",
                "Hierodula patellifera",
            ],
            "mantis",
        ),
    },
    "dracula": dict.fromkeys(
        ["Dracula", "Masdevallia", "Pleurothallis", "Stelis", "Lepanthes"], "orchid"
    ),
    "coral_mimic": {
        **dict.fromkeys(
            [
                "Lampropeltis elapsoides",
                "Lampropeltis pyromelana",
                "Lampropeltis getula",
            ],
            "kingsnake",
        ),
        "Lampropeltis triangulum": "milk snake",
        "Cemophora coccinea": "scarlet snake",
        "Pantherophis": "rat snake",
        "Thamnophis": "garter snake",
        "Nerodia": "water snake",
    },
    "owl_butterfly": {
        "Caligo": "owl butterfly",
        "Morpho": "morpho butterfly",
        "Heliconius": "longwing butterfly",
        "Siproeta": "brush-footed butterfly",
        "Opsiphanes": "brush-footed butterfly",
    },
}
KINGDOM = {k: ("plant" if k == "dracula" else "animal") for k in PANEL}
HOVER_GROUP = {
    "Musca domestica": "house fly",
    "Calliphora vicina": "blow fly",
    "Lucilia sericata": "blow fly",
}  # other flies: hoverfly


def truth_levels(system):
    P = PANEL[system]
    taxa = P["mimic"] + P["relative"]
    common = (
        pd.read_csv(f"{D8}/inat_names.csv")
        .fillna("")
        .set_index("taxon")
        .common.to_dict()
    )
    g = GROUP[system]
    assert set(taxa) == set(g), (system, set(taxa) ^ set(g))
    return {
        "original": dict.fromkeys(taxa, P["truth"]),
        "group": {t: g[t] for t in taxa},
        "common": {t: (common[t].lower() or g[t]) for t in taxa},
        "genus": {t: t.split()[0] for t in taxa},
        "kingdom": dict.fromkeys(taxa, KINGDOM[system]),
    }
