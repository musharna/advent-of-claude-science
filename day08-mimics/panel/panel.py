# Mimic panel: per mimic, the mimic taxa, non-mimic relatives, and the real thing it imitates ("target"),
# with the target word for the models and the zero-shot label pair (target, what the mimic really is).
a = lambda w: ("an " if w[0] in "aeiou" else "a ") + w  # "an ant", "an owl", "a wasp"
PANEL = {
    "ant_spider": dict(
        word="ant",
        truth="spider",
        mimic=["Myrmarachne"],
        relative=["Phidippus", "Salticus", "Evarcha", "Plexippus"],
        target=["Camponotus", "Formica", "Oecophylla", "Lasius"],
    ),
    "clearwing": dict(
        word="wasp",
        truth="moth",
        mimic=["Sesia", "Synanthedon", "Paranthrene", "Pennisetia"],
        relative=["Pyrausta", "Autographa", "Ematurga", "Zygaena"],
        target=["Vespula", "Polistes", "Vespa crabro", "Dolichovespula"],
    ),
    "orchid_mantis": dict(
        word="flower",
        truth="mantis",
        mimic=["Hymenopus coronatus"],
        relative=[
            "Mantis religiosa",
            "Tenodera sinensis",
            "Stagmomantis carolina",
            "Hierodula patellifera",
        ],
        target=["Rosa", "Hibiscus", "Papaver", "Bauhinia"],
    ),
    "dracula": dict(
        word="mushroom",
        truth="orchid",
        mimic=["Dracula"],
        relative=["Masdevallia", "Pleurothallis", "Stelis", "Lepanthes"],
        target=["Amanita", "Russula", "Agaricus", "Mycena"],
    ),
    "coral_mimic": dict(
        word="coral snake",
        truth="harmless snake",
        mimic=[
            "Lampropeltis elapsoides",
            "Lampropeltis triangulum",
            "Lampropeltis pyromelana",
            "Cemophora coccinea",
        ],
        relative=["Pantherophis", "Thamnophis", "Nerodia", "Lampropeltis getula"],
        target=[
            "Micrurus fulvius",
            "Micrurus tener",
            "Micruroides euryxanthus",
            "Micrurus nigrocinctus",
        ],
    ),
    "owl_butterfly": dict(
        word="owl",
        truth="butterfly",
        mimic=["Caligo"],
        relative=["Morpho", "Siproeta", "Heliconius", "Opsiphanes"],
        target=["Bubo", "Strix", "Megascops", "Athene"],
    ),
}
