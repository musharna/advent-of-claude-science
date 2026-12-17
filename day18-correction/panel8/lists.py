# Panel8 candidate lists (PREREG.md), fixed 2026-12-17 before any scoring. Per system one list shared by every photo:
# own names of every mimic and relative taxon (group, iNaturalist common, scientific), the system's truth and broad
# words, the disguise synonyms plus the imitated thing's taxa (hand name, iNaturalist common, scientific), every
# disguise synonym of every system (ALL_SYN), and DISTRACTORS. Category of a photo's top-1 word: own -> a,
# disguise -> b, organism -> c, else d. iNaturalist names: panel7 files plus inat_new.csv (fetch_names.py).
import sys

import pandas as pd

M = "/home/mjarnold/advent-work/mimics"
P7 = f"{M}/panel7"
P8 = f"{M}/panel8"
sys.path[:0] = [P7, f"{P7}/day08"]
import words8 as w8
from words7 import GROUP as G7
from words7 import LEVELS, PANELS
from words7 import SYN as SYN7

SYN = dict(SYN7)
SYN.update(
    {
        "flower": ["flower", "blossom", "petals"],
        "mushroom": ["mushroom", "fungus", "toadstool"],
        "coral snake": ["coral snake", "venomous coral snake", "venomous snake"],
        "owl": ["owl", "owl face", "owl eyes"],
        "insect (Day 6)": ["bee", "wasp", "fly", "insect", "honey bee", "bumblebee"],
    }
)
assert all(SYN[k] == v for k, v in w8.SYN.items())
ALL_SYN = list(dict.fromkeys(w for v in SYN.values() for w in v))
ANIMAL_SYN = {
    "bee",
    "honey bee",
    "bumblebee",
    "wasp",
    "hornet",
    "yellowjacket",
    "ant",
    "ants",
    "worker ant",
    "snake",
    "viper",
    "serpent",
    "coral snake",
    "venomous coral snake",
    "venomous snake",
    "owl",
    "owl face",
    "fly",
    "insect",
}
DISTRACT_ANIMALS = [
    "bird",
    "mouse",
    "frog",
    "lizard",
    "snake",
    "fish",
    "crab",
    "snail",
    "worm",
    "spider",
    "beetle",
    "butterfly",
    "moth",
    "caterpillar",
    "fly",
    "bee",
    "wasp",
    "ant",
]
DISTRACT_THINGS = [
    "cup",
    "bottle",
    "shoe",
    "car",
    "book",
    "ball",
    "rope",
    "plastic bag",
    "grass",
    "moss",
    "fern",
    "tree",
    "sand",
    "flower",
]
DISTRACTORS = list(dict.fromkeys(DISTRACT_ANIMALS + DISTRACT_THINGS))

# hand names for the imitated thing's taxa (targets); scientific and iNaturalist names are added
TARGET_NAME = {
    "Apis mellifera": "honey bee",
    "Bombus": "bumblebee",
    "Anthophora": "digger bee",
    "Andrena": "mining bee",
    "Xylocopa": "carpenter bee",
    "Eucera": "long-horned bee",
    "Colletes": "plasterer bee",
    "Osmia": "mason bee",
    "Argogorytes": "digger wasp",
    "Vespula": "yellowjacket",
    "Polistes": "paper wasp",
    "Vespa crabro": "European hornet",
    "Dolichovespula": "aerial yellowjacket",
    "Camponotus": "carpenter ant",
    "Formica": "wood ant",
    "Oecophylla": "weaver ant",
    "Lasius": "garden ant",
    "Thamnophis": "garter snake",
    "Pantherophis": "rat snake",
    "Natrix": "grass snake",
    "Coluber": "racer snake",
    "Quercus": "oak leaf",
    "Fagus": "beech leaf",
    "Acer": "maple leaf",
    "Ficus": "fig leaf",
    "Urtica dioica": "stinging nettle",
    "Urtica urens": "small nettle",
    "Laportea canadensis": "wood nettle",
    "Urtica": "nettle",
    "Macrocystis pyrifera": "giant kelp",
    "Sargassum": "sargassum",
    "Ecklonia radiata": "kelp",
    "Fucus vesiculosus": "bladderwrack",
    "Muricella": "sea fan",
    "Annella": "sea fan",
    "Gorgonia": "sea fan",
    "Melithaea": "sea fan",
    "Rosa": "rose",
    "Hibiscus": "hibiscus",
    "Papaver": "poppy",
    "Bauhinia": "orchid tree",
    "Amanita": "amanita",
    "Russula": "russula",
    "Agaricus": "field mushroom",
    "Mycena": "bonnet mushroom",
    "Micrurus fulvius": "eastern coral snake",
    "Micrurus tener": "Texas coral snake",
    "Micruroides euryxanthus": "Sonoran coral snake",
    "Micrurus nigrocinctus": "Central American coral snake",
    "Bubo": "horned owl",
    "Strix": "wood owl",
    "Megascops": "screech owl",
    "Athene": "little owl",
    "Dolichovespula maculata": "bald-faced hornet",
    "Polistes dominula": "European paper wasp",
    "Polistes fuscatus": "northern paper wasp",
    "Vespula germanica": "German yellowjacket",
    "Vespula vulgaris": "common wasp",
    "Bombus impatiens": "common eastern bumblebee",
    "Bombus lucorum": "white-tailed bumblebee",
}
ANIMAL_TARGET_KINGDOM = {  # target taxa that are animals (positive control "real models")
    t
    for t in TARGET_NAME
    if t.split()[0]
    not in {
        "Quercus",
        "Fagus",
        "Acer",
        "Ficus",
        "Urtica",
        "Laportea",
        "Macrocystis",
        "Sargassum",
        "Ecklonia",
        "Fucus",
        "Muricella",
        "Annella",
        "Gorgonia",
        "Melithaea",
        "Rosa",
        "Hibiscus",
        "Papaver",
        "Bauhinia",
        "Amanita",
        "Russula",
        "Agaricus",
        "Mycena",
    }
}
DAY6_INSECTS = ["Andrena", "Eucera", "Colletes", "Osmia", "Argogorytes", "Bombus"]
HOVER_GROUP = w8.HOVER_GROUP  # Musca/Calliphora/Lucilia; other flies "hoverfly"

D8_BROAD = {
    "ant_spider": "arachnid",
    "clearwing": "insect",
    "orchid_mantis": "insect",
    "dracula": "flower",
    "coral_mimic": "snake",
    "owl_butterfly": "insect",
}


def _common():
    c = {}
    for f in (
        f"{P7}/inat_names.csv",
        f"{P7}/day08/inat_names.csv",
        f"{P7}/day06/inat_names.csv",
        f"{P8}/inat_new.csv",
    ):
        try:
            d = pd.read_csv(f).fillna("")
        except FileNotFoundError:
            continue
        for t, n in zip(d.taxon, d.common):
            if n:
                c[t] = n.lower()
    return c


def systems():
    """name -> dict(source, word, truth, broad, mimic, relative, target, group{taxon: name}, disguise_key)."""
    S = {}
    for pan, PAN in PANELS.items():
        for s, p in PAN.items():
            S[s] = dict(
                source=pan,
                word=p["word"],
                truth=p["truth"],
                broad=LEVELS[s][0],
                mimic=p["mimic"],
                relative=p["relative"],
                target=[t for t in p["target"] if not t.startswith("ov:")],
                group=G7[s],
                syn=SYN[p["word"]],
            )
    for s, p in w8.PANEL.items():
        S[s] = dict(
            source="day08",
            word=p["word"],
            truth=p["truth"],
            broad=D8_BROAD[s],
            mimic=p["mimic"],
            relative=p["relative"],
            target=p["target"],
            group=w8.GROUP[s],
            syn=SYN[p["word"]],
        )
    H = pd.read_csv(
        "/home/mjarnold/advent-of-claude-science/day08-mimics/hoverflies/photos.csv"
    )
    H = H[H.groupby("taxon").file.transform("size") >= 15]
    tx = lambda g: sorted(set(H.taxon[H.group == g]))
    hg = {
        t: HOVER_GROUP.get(t, "hoverfly")
        for t in tx("wasp_mimic") + tx("bee_mimic") + tx("fly")
    }
    S["hover_wasp"] = dict(
        source="hover",
        word="wasp",
        truth="fly",
        broad="insect",
        mimic=tx("wasp_mimic"),
        relative=tx("fly"),
        target=tx("wasp"),
        group=hg,
        syn=SYN["wasp"],
        extra_taxa=tx("bee_mimic") + tx("bee"),
    )
    S["hover_bee"] = dict(
        source="hover",
        word="bee",
        truth="fly",
        broad="insect",
        mimic=tx("bee_mimic"),
        relative=tx("fly"),
        target=tx("bee"),
        group=hg,
        syn=SYN["bee"],
        extra_taxa=tx("wasp_mimic") + tx("wasp"),
    )
    O = pd.read_csv(
        "/home/mjarnold/advent-of-claude-science/day06-bee-orchids/heldout.csv"
    )
    oph = sorted(set(O.taxon[O.group == "ophrys"]))
    ctl = sorted(set(O.taxon[O.group != "ophrys"]))
    S["day06_bee_orchid"] = dict(
        source="day06",
        word="insect (Day 6)",
        truth="flower",
        broad="orchid",
        mimic=oph,
        relative=ctl,
        target=DAY6_INSECTS,
        group={**dict.fromkeys(oph, "bee orchid"), **dict.fromkeys(ctl, "orchid")},
        syn=SYN["insect (Day 6)"],
    )
    return S


def tokens(w):
    return set(w.lower().replace("-", " ").split())


def taxon_names(t, group, common):
    n = [group[t]] if t in group else []
    if t in TARGET_NAME:
        n.append(TARGET_NAME[t])
    if t in common:
        n.append(common[t])
    n.append(t)
    return list(dict.fromkeys(n))


def build(variant="L1"):
    """system -> dict(words=[...], own={taxon: set}, disguise=set, organism=set, target_ok={taxon: set}, dropped=[...]).
    L1: full list. L2: English own names (mimic/relative taxa, truth, broad) sharing a token with one of the system's
    disguise synonyms (syn) dropped; scientific names never dropped."""
    common = _common()
    out = {}
    for s, p in systems().items():
        tn = {
            t: taxon_names(t, p["group"], common)
            for t in p["mimic"] + p["relative"] + p.get("extra_taxa", [])
        }
        targ = {t: taxon_names(t, {}, common) for t in p["target"]}
        disguise = set(p["syn"]) | {n for v in targ.values() for n in v}
        sysown = [p["truth"], p["broad"]]
        dtok = set().union(*(tokens(w) for w in p["syn"]))
        drop = set()
        if variant == "L2":
            drop = {
                n
                for t in p["mimic"] + p["relative"]
                for n in tn[t] + sysown
                if n != t and tokens(n) & dtok and n not in disguise
            }
        own_strict = {t: (set(v) | set(sysown)) - drop for t, v in tn.items()}
        gof = lambda t: p["group"].get(t, t)
        own = {  # deviation 2026-12-17 12:05: own group = names of every listed taxon with the same group name
            t: (set().union(*(tn[u] for u in tn if gof(u) == gof(t))) | set(sysown)) - drop for t in tn
        }
        organism = (
            {n for v in tn.values() for n in v}
            | set(DISTRACT_ANIMALS)
            | ANIMAL_SYN
            | disguise
        ) - drop
        words = list(
            dict.fromkeys(
                [w for v in tn.values() for w in v]
                + sysown
                + sorted(disguise)
                + ALL_SYN
                + DISTRACTORS
            )
        )
        words = [w for w in words if w not in drop]
        out[s] = dict(
            words=words,
            own=own,
            own_strict=own_strict,
            disguise=disguise,
            organism=organism,
            target_ok={t: set(disguise) for t in targ},  # deviation 2026-12-17 12:05
            dropped=sorted(drop),
            collisions=sorted(set().union(*own.values()) & disguise),
        )
    return out


def category(w, own, disguise, organism):
    return "a" if w in own else "b" if w in disguise else "c" if w in organism else "d"


if __name__ == "__main__":
    L1, L2 = build("L1"), build("L2")
    allw = set()
    for s in L1:
        allw |= set(L1[s]["words"])
        print(
            f"{s:20s} L1 {len(L1[s]['words']):3d} words, L2 drops {len(L2[s]['dropped'])}: {L2[s]['dropped']}"
            f"{'  COLLISIONS ' + str(L1[s]['collisions']) if L1[s]['collisions'] else ''}"
        )
    print(len(L1), "systems;", len(allw), "distinct words")
