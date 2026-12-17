# Word lists for panel7 (PREREG.md), fixed 2026-12-16 before any scoring. Per system: disguise-word synonyms (first =
# the panel's own word), and truth levels: original (panel truth), group (per taxon, below), common (iNaturalist English
# name per taxon, inat_names.csv; empty -> group name), genus (first word of the taxon), broad, kingdom.
import sys

import pandas as pd

M = "/home/mjarnold/advent-work/mimics"
sys.path[:0] = [f"{M}/panel2", f"{M}/panel3", f"{M}/panel4"]
from panel2 import PANEL2
from panel3 import PANEL3
from panel4 import PANEL4

PANELS = {"panel3": PANEL3, "panel2": PANEL2, "panel4": PANEL4}

SYN = {
    "twig": ["twig", "stick", "branch", "dry twig"],
    "dead leaf": ["dead leaf", "leaf", "dry leaf", "leaf litter"],
    "leaf": ["leaf", "green leaf", "leaves", "foliage"],
    "seaweed": ["seaweed", "kelp", "algae"],
    "bird droppings": ["bird droppings", "bird poop", "bird dropping", "bird feces"],
    "thorn": ["thorn", "thorns", "rose thorn", "spike"],
    "stone": ["stone", "pebble", "rock", "stones"],
    "tree bark": ["tree bark", "bark", "lichen", "tree trunk"],
    "rocks": ["rocks", "rock", "stone", "reef rock"],
    "coral": ["coral", "sea fan", "gorgonian", "soft coral"],
    "leaves": ["leaves", "leaf", "foliage", "green leaves"],
    "eyes": ["eyes", "eye", "owl eyes", "staring eyes"],
    "bee": ["bee", "honey bee", "bumblebee"],
    "wasp": ["wasp", "hornet", "yellowjacket"],
    "ant": ["ant", "ants", "worker ant"],
    "snake": ["snake", "viper", "serpent"],
    "stinging nettle": ["stinging nettle", "nettle", "nettle plant"],
}

# broad class, kingdom
LEVELS = {
    "twig_stick": ("insect", "animal"),
    "twig_inchworm": ("insect", "animal"),
    "leaf_mantis": ("insect", "animal"),
    "leaf_katydid": ("insect", "animal"),
    "leaf_fish": ("fish", "animal"),
    "seaweed_fish": ("fish", "animal"),
    "dropping_caterpillar": ("insect", "animal"),
    "dropping_moth": ("insect", "animal"),
    "dropping_spider": ("arachnid", "animal"),
    "thorn_treehopper": ("insect", "animal"),
    "stone_plant": ("flowering plant", "plant"),
    "bee_hoverfly": ("insect", "animal"),
    "bee_robberfly": ("insect", "animal"),
    "bee_moth": ("insect", "animal"),
    "wasp_beetle": ("insect", "animal"),
    "wasp_moth": ("insect", "animal"),
    "ant_spider2": ("arachnid", "animal"),
    "snake_caterpillar": ("insect", "animal"),
    "leaf_butterfly": ("insect", "animal"),
    "leaf_insect": ("insect", "animal"),
    "nettle_mimic": ("flowering plant", "plant"),
    "bee_orchid": ("flower", "plant"),
    "bark_moth": ("insect", "animal"),
    "bark_gecko": ("lizard", "animal"),
    "rock_fish": ("fish", "animal"),
    "coral_seahorse": ("fish", "animal"),
    "glass_butterfly": ("insect", "animal"),
    "eyespot_moth": ("insect", "animal"),
    "eyespot_butterfly": ("insect", "animal"),
}

CAT_LARVA = {
    "Danaus plexippus": "monarch caterpillar",
    "Hyphantria cunea": "webworm",
    "Malacosoma americana": "tent caterpillar",
    "Lymantria dispar": "spongy moth caterpillar",
}
GROUP = {
    "twig_stick": {
        **dict.fromkeys(
            [
                "Diapheromera",
                "Ramulus",
                "Clitarchus hookeri",
                "Medauroidea extradentata",
            ],
            "stick insect",
        ),
        **dict.fromkeys(
            [
                "Melanoplus",
                "Schistocerca",
                "Dissosteira carolina",
                "Romalea microptera",
            ],
            "grasshopper",
        ),
    },
    "twig_inchworm": {
        **dict.fromkeys(
            [
                "Biston betularia",
                "Nematocampa resistaria",
                "Campaea margaritaria",
                "Ennomos",
            ],
            "inchworm",
        ),
        **CAT_LARVA,
    },
    "leaf_mantis": dict.fromkeys(
        [
            "Deroplatys",
            "Phyllocrania paradoxa",
            "Acanthops",
            "Mantis religiosa",
            "Tenodera sinensis",
            "Stagmomantis carolina",
            "Hierodula",
        ],
        "mantis",
    ),
    "leaf_katydid": dict.fromkeys(
        [
            "Microcentrum",
            "Typophyllum",
            "Pterochroza ocellata",
            "Cycloptera",
            "Conocephalus",
            "Orchelimum",
            "Neoconocephalus",
            "Atlanticus",
        ],
        "katydid",
    ),
    "leaf_fish": {
        "Monocirrhus polyacanthus": "leaffish",
        "Lobotes surinamensis": "tripletail",
        "Platax pinnatus": "batfish",
        "Chaetodipterus faber": "spadefish",
        "Lepomis macrochirus": "sunfish",
        "Perca flavescens": "perch",
        "Pterophyllum scalare": "angelfish",
    },
    "seaweed_fish": {
        "Phycodurus eques": "sea dragon",
        "Phyllopteryx taeniolatus": "sea dragon",
        "Histrio": "frogfish",
        "Solenostomus": "pipefish",
        "Hippocampus abdominalis": "seahorse",
        "Hippocampus whitei": "seahorse",
        "Syngnathus": "pipefish",
        "Antennarius commerson": "frogfish",
    },
    "dropping_caterpillar": {
        **dict.fromkeys(
            ["Heraclides cresphontes", "Papilio demoleus", "Papilio aegeus"],
            "swallowtail caterpillar",
        ),
        "Acronicta alni": "dagger moth caterpillar",
        **CAT_LARVA,
    },
    "dropping_moth": {
        **dict.fromkeys(
            [
                "Ponometia candefacta",
                "Eudryas grata",
                "Eudryas unio",
                "Agrotis ipsilon",
                "Noctua pronuba",
                "Pseudaletia unipuncta",
                "Xestia c-nigrum",
            ],
            "owlet moth",
        ),
        "Cilix glaucata": "hooktip moth",
    },
    "dropping_spider": {
        **dict.fromkeys(
            [
                "Celaenia excavata",
                "Cyrtarachne",
                "Araneus diadematus",
                "Neoscona crucifera",
                "Araneus trifolium",
                "Larinioides",
            ],
            "orb weaver",
        ),
        "Phrynarachne": "crab spider",
    },
    "thorn_treehopper": dict.fromkeys(
        [
            "Umbonia crassicornis",
            "Enchenopa latipes",
            "Enchenopa binotata",
            "Stictocephala",
            "Entylia carinata",
            "Publilia concava",
            "Ophiderma",
        ],
        "treehopper",
    ),
    "stone_plant": {
        **dict.fromkeys(
            ["Lithops", "Pleiospilos", "Argyroderma", "Conophytum"], "succulent"
        ),
        **dict.fromkeys(
            [
                "Carpobrotus",
                "Mesembryanthemum crystallinum",
                "Delosperma",
                "Lampranthus",
            ],
            "ice plant",
        ),
    },
    "bee_hoverfly": {
        **dict.fromkeys(
            ["Eristalis", "Volucella bombylans", "Merodon equestris", "Criorhina"],
            "hoverfly",
        ),
        "Musca": "house fly",
        "Lucilia": "blow fly",
        "Calliphora": "blow fly",
        "Sarcophaga": "flesh fly",
    },
    "bee_robberfly": dict.fromkeys(
        ["Laphria", "Efferia", "Promachus", "Diogmites", "Machimus"], "robber fly"
    ),
    "bee_moth": dict.fromkeys(
        ["Hemaris", "Macroglossum stellatarum", "Sphinx", "Hyles", "Manduca"],
        "hawk moth",
    ),
    "wasp_beetle": dict.fromkeys(
        [
            "Clytus",
            "Neoclytus",
            "Xylotrechus",
            "Megacyllene",
            "Rhagium",
            "Monochamus",
            "Prionus",
            "Anoplophora",
        ],
        "longhorn beetle",
    ),
    "wasp_moth": dict.fromkeys(
        [
            "Amata",
            "Cosmosoma",
            "Syntomeida",
            "Horama",
            "Spilosoma",
            "Arctia",
            "Hypercompe",
            "Estigmene",
        ],
        "tiger moth",
    ),
    "ant_spider2": {
        **dict.fromkeys(["Castianeira", "Myrmecotypus", "Trachelas"], "sac spider"),
        **dict.fromkeys(["Synemosyna", "Hentzia", "Pelegrina"], "jumping spider"),
        "Tibellus": "running crab spider",
    },
    "snake_caterpillar": {
        **dict.fromkeys(
            [
                "Deilephila",
                "Hemeroplanes",
                "Eumorpha",
                "Manduca",
                "Hyles",
                "Sphinx",
                "Ceratomia",
            ],
            "hornworm",
        ),
        "Papilio troilus": "swallowtail caterpillar",
    },
    "leaf_butterfly": dict.fromkeys(
        [
            "Kallima",
            "Zaretis",
            "Anaea",
            "Memphis",
            "Vanessa",
            "Junonia",
            "Limenitis",
            "Heliconius",
        ],
        "brush-footed butterfly",
    ),
    "leaf_insect": {
        **dict.fromkeys(["Phyllium", "Pulchriphyllium"], "leaf insect"),
        **dict.fromkeys(
            ["Diapheromera", "Extatosoma", "Medauroidea", "Carausius"], "stick insect"
        ),
    },
    "nettle_mimic": dict.fromkeys(
        ["Lamium album", "Mentha", "Salvia", "Stachys", "Glechoma"], "mint family plant"
    ),
    "bee_orchid": dict.fromkeys(
        [
            "Ophrys apifera",
            "Ophrys",
            "Orchis",
            "Dactylorhiza",
            "Anacamptis",
            "Serapias",
        ],
        "orchid",
    ),
    "bark_moth": {
        "Catocala": "underwing moth",
        **dict.fromkeys(
            ["Biston betularia", "Alcis repandata", "Phigalia titea"], "geometer moth"
        ),
        **dict.fromkeys(
            [
                "Utetheisa ornatrix",
                "Hypercompe scribonia",
                "Arctia caja",
                "Callimorpha dominula",
            ],
            "tiger moth",
        ),
    },
    "bark_gecko": {"Uroplatus": "leaf-tailed gecko", "Phelsuma": "day gecko"},
    "rock_fish": {
        "Synanceia": "stonefish",
        "Scorpaenopsis": "scorpionfish",
        "Inimicus": "scorpionfish",
        "Pterois": "lionfish",
        "Dendrochirus": "lionfish",
    },
    "coral_seahorse": {
        **dict.fromkeys(
            ["Hippocampus bargibanti", "Hippocampus denise", "Hippocampus pontohi"],
            "pygmy seahorse",
        ),
        **dict.fromkeys(
            ["Hippocampus kuda", "Hippocampus erectus", "Hippocampus reidi"], "seahorse"
        ),
    },
    "glass_butterfly": {
        **dict.fromkeys(
            ["Greta", "Oleria", "Pseudoscada", "Cithaerias"], "clearwing butterfly"
        ),
        **dict.fromkeys(
            ["Mechanitis", "Melinaea", "Hypothyris", "Tithorea"], "tigerwing butterfly"
        ),
    },
    "eyespot_moth": dict.fromkeys(
        [
            "Automeris io",
            "Automeris",
            "Dryocampa rubicunda",
            "Anisota",
            "Citheronia regalis",
            "Eacles imperialis",
        ],
        "silk moth",
    ),
    "eyespot_butterfly": dict.fromkeys(
        [
            "Aglais io",
            "Aglais urticae",
            "Vanessa atalanta",
            "Nymphalis antiopa",
            "Polygonia c-album",
        ],
        "brush-footed butterfly",
    ),
}

# Test B: object classes (panel targets), their word, family (baseline excludes the same family), and the reverse names:
# per masquerade/crypsis system using that object, the mimics' group names (primary) and the panel truth word (secondary).
OBJECTS = {  # class: (word, family, [(panel, system), ...] whose targets form the class)
    "twig": ("twig", "wood", [("panel3", "twig_stick"), ("panel3", "twig_inchworm")]),
    "dead leaf": (
        "dead leaf",
        "leaf",
        [("panel3", "leaf_mantis"), ("panel3", "leaf_fish")],
    ),
    "leaf": ("leaf", "leaf", [("panel3", "leaf_katydid")]),
    "leaves": ("leaves", "leaf", [("panel4", "glass_butterfly")]),
    "seaweed": ("seaweed", "seaweed", [("panel3", "seaweed_fish")]),
    "bird droppings": ("bird droppings", "droppings", [("panel6", "verified")]),
    "thorn": ("thorn", "wood", [("panel3", "thorn_treehopper")]),
    "tree bark": (
        "tree bark",
        "wood",
        [("panel4", "bark_moth"), ("panel4", "bark_gecko")],
    ),
    "stone": ("stone", "rock", [("panel3", "stone_plant")]),
    "rocks": ("rocks", "rock", [("panel4", "rock_fish")]),
    "coral": ("coral", "coral", [("panel4", "coral_seahorse")]),
}
REVERSE = {  # system: object class
    "twig_stick": "twig",
    "twig_inchworm": "twig",
    "leaf_mantis": "dead leaf",
    "leaf_fish": "dead leaf",
    "leaf_katydid": "leaf",
    "seaweed_fish": "seaweed",
    "dropping_caterpillar": "bird droppings",
    "dropping_moth": "bird droppings",
    "dropping_spider": "bird droppings",
    "thorn_treehopper": "thorn",
    "stone_plant": "stone",
    "bark_moth": "tree bark",
    "bark_gecko": "tree bark",
    "rock_fish": "rocks",
    "coral_seahorse": "coral",
    "glass_butterfly": "leaves",
}
PLANT_SYSTEMS = {"stone_plant", "nettle_mimic", "bee_orchid"}


def a(w):
    return ("an " if w[0].lower() in "aeiou" else "a ") + w


def prompt(w):
    return f"a photo of {a(w)}"


def truth_levels(system, panel):
    """level -> per-taxon dict {taxon: name} (single-name levels map every taxon to one name)."""
    P = PANELS[panel][system]
    taxa = P["mimic"] + P["relative"]
    common = (
        pd.read_csv(f"{M}/panel7/inat_names.csv")
        .fillna("")
        .set_index("taxon")
        .common.to_dict()
    )
    g = GROUP[system]
    assert set(taxa) == set(g), (system, set(taxa) ^ set(g))
    broad, king = LEVELS[system]
    return {
        "original": dict.fromkeys(taxa, P["truth"]),
        "group": {t: g[t] for t in taxa},
        "common": {t: (common[t].lower() or g[t]) for t in taxa},
        "genus": {t: t.split()[0] for t in taxa},
        "broad": dict.fromkeys(taxa, broad),
        "kingdom": dict.fromkeys(taxa, king),
    }


def tokens(w):
    return set(w.lower().replace("-", " ").split())
