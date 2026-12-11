"""Per-species table for the C figure: Linnaeus opening hour and early edge relative to the null's early edge.
Input: results_c.json. Output: fig/species_c.csv. Run from flower-clock/: python -I fig/make_csv_c.py"""

import csv
import json

COMMON = {
    "Tragopogon pratensis": "goat's-beard",
    "Leontodon hispidus": "rough hawkbit",
    "Picris echioides": "bristly oxtongue",
    "Cichorium intybus": "chicory",
    "Crepis tectorum": "narrow-leaved hawk's-beard",
    "Sonchus oleraceus": "sow thistle",
    "Taraxacum": "dandelion",
    "Convolvulus tricolor": "dwarf morning glory",
    "Reichardia tingitana": "false sow thistle",
    "Hieracium umbellatum": "narrow-leaved hawkweed",
    "Sonchus arvensis": "field sow thistle",
    "Scorzoneroides autumnalis": "autumn hawkbit",
    "Cicerbita alpina": "alpine sow thistle",
    "Lactuca sativa": "lettuce",
    "Dimorphotheca pluvialis": "rain daisy",
    "Nymphaea alba": "white water lily",
    "Anthericum ramosum": "St Bernard's lily",
    "Hedypnois rhagadioloides": "Cretan weed",
    "Pilosella officinarum": "mouse-ear hawkweed",
    "Lysimachia arvensis": "scarlet pimpernel",
    "Petrorhagia prolifera": "proliferous pink",
    "Hypochaeris glabra": "smooth cat's-ear",
    "Modiola caroliniana": "bristly mallow",
    "Spergularia rubra": "red sand-spurry",
    "Mesembryanthemum crystallinum": "common ice plant",
    "Mesembryanthemum nodiflorum": "slender-leaved ice plant",
}

res = json.load(open("results_c.json"))
e0 = res["controls"]["null_E"]
with open("fig/species_c.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["name", "common", "open", "n", "rel", "lo", "hi"])
    for s in res["species"]:
        if s["open"] is None:
            continue
        e, (lo, hi) = s["E"]
        w.writerow(
            [s["name"], COMMON[s["name"]], s["open"], s["n"], e - e0, lo - e0, hi - e0]
        )
