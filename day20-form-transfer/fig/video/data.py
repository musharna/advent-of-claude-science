"""Data for the Day 20 video: per-form results, per-photo scores and the numbers shown on screen, each asserted.
Paths are relative to this day's folder; photos shown in scene 3 and the hook are read from a local photo cache."""

import csv
import json
import os

import numpy as np
import skia

import style as S

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = os.path.dirname(os.path.dirname(HERE))  # .../day20-form-transfer
MONO = skia.Typeface.MakeFromFile(os.path.join(S.FONTS, "DejaVuSansMono.ttf"))
BG, MINT, CREAM, DIMT = (9, 20, 17), (120, 230, 190), (242, 236, 222), (110, 150, 135)
TAN, MINT_DIM = (240, 170, 120), (62, 84, 76)
BULK = S.BULK
OPEN = {"4": "CC BY 2.0", "5": "CC BY-SA 2.0", "9": "CC0", "10": "public domain"}

# ---------------------------------------------------------------- data
REF = json.load(open(f"{DAY}/results/transfer_real.json"))["forms"]
TEST = list(csv.DictReader(open(f"{DAY}/fig/photo_scores.csv")))
PUR = list(csv.DictReader(open(f"{DAY}/fig/photo_scores_purpurata.csv")))
assert len(PUR) == 1839 and len(TEST) == 12916
SLATE = [float(r["s_coerulea"]) for r in PUR if r["lipcolor"] == "slate"]
OTHER = [float(r["s_coerulea"]) for r in PUR if r["lipcolor"] != "slate"]
assert len(SLATE) == 326 and len(OTHER) == 1513

VIO = [
    r
    for r in TEST
    if r["species"] == "Phalaenopsis violacea"
    and r["form"] in ("coerulea", "plain", "tipo")
]
VIO_N = len(VIO)
VIO_A = REF["coerulea"]["orchidclip"]["per_species"]["Phalaenopsis violacea"]
assert VIO_N == 388 and round(VIO_A, 2) == 0.89
VIO_OPEN = sorted(
    [r for r in VIO if r["license"] in OPEN], key=lambda r: float(r["s_coerulea"])
)
assert len(VIO_OPEN) == 23
PER_SP = REF["coerulea"]["orchidclip"]["per_species"]
assert len(PER_SP) == 31

FORMS = [
    "alba",
    "coerulea",
    "rubra",
    "striata",
    "semialba",
    "flammea",
    "suave",
    "vinicolor",
]
VERD = {
    "TRANSFERS": "carries over",
    "UNCLEAR": "unclear",
    "DOES NOT TRANSFER": "does not",
}
ROWS = []
for f in FORMS:
    o = REF[f]
    ROWS.append(
        (
            f,
            o["n_units"],
            o["orchidclip"]["A"],
            o["orchidclip"]["perm_q95"],
            o["hist_global"]["A"],
            o["verdict"],
        )
    )
assert [round(r[2], 3) for r in ROWS] == [
    0.958,
    0.855,
    0.809,
    0.601,
    0.797,
    0.601,
    0.596,
    0.507,
]
PERM_MEANS = [REF[f]["orchidclip"]["perm_mean"] for f in FORMS]
assert (round(min(PERM_MEANS), 2), round(max(PERM_MEANS), 2)) == (0.48, 0.79)

MORPH = f"{DAY}/morph/images"
BASES = [
    "violacea",
    "bellina",
    "pulcherrima",
    "labiata",
    "mossiae",
    "anceps",
    "maxima",
    "percivaliana",
    "walkeriana",
    "trianae",
    "purpurata",
]
BASE_SP = {
    "violacea": "Phal. violacea",
    "bellina": "Phal. bellina",
    "pulcherrima": "Phal. pulcherrima",
    "purpurata": "C. purpurata",
}


def swarm(vals, lo, hi, x0, x1, r):
    """Dot positions: bin by x, stack upward."""
    xs = x0 + (np.array(vals) - lo) / (hi - lo) * (x1 - x0)
    order = np.argsort(xs)
    placed, out = {}, [None] * len(vals)
    for i in order:
        b = int(xs[i] // (2 * r))
        k = placed.get(b, 0)
        placed[b] = k + 1
        out[i] = (b * 2 * r + r, k)
    return out


PERM = REF["coerulea"]["orchidclip"]
assert (round(PERM["perm_mean"], 2), round(PERM["perm_q95"], 2), round(PERM["A"], 2)) == (0.68, 0.81, 0.85)
N_SP = len({r["species"] for r in TEST})
assert N_SP == 36

# color alone (audit/): the best of four color models, three with the same direction rule and one trained classifier
FG_ALL = json.load(open(f"{DAY}/audit/audit_results.json"))["1_fair_color"]
TRAINED = json.load(open(f"{DAY}/audit/trained_color.json"))
LIP = ["alba", "coerulea", "rubra", "semialba", "suave", "vinicolor"]
COLOR = {f: max([FG_ALL[f][k] for k in ("fg_raw", "fg_sqrt", "fg_scal")] + [TRAINED[f]["A"]["trained_color"][0]]) for f in LIP}
assert (COLOR["alba"], COLOR["coerulea"], COLOR["rubra"]) == (0.9546, 0.806, 0.784)
# scene 6: only coerulea's lead over every color model has a 95% CI above 0
LEAD_LOW = {f: min([FG_ALL[f][f"delta_{k}"][1] for k in ("fg_raw", "fg_sqrt", "fg_scal")] + [TRAINED[f]["delta"]["trained_color"][1]]) for f in LIP}
assert [f for f in LIP if LEAD_LOW[f] > 0] == ["coerulea"]
PETAL = ["flammea", "striata"]  # the planted check failed for these, so no verdict
PLANTED = json.load(open(f"{DAY}/results/harness_planted.json"))["forms"]
assert all(PLANTED[f]["verdict"] != "TRANSFERS" for f in PETAL)
assert all(PLANTED[f]["verdict"] == "TRANSFERS" for f in LIP)
ROWS2 = [
    (f, REF[f]["n_units"], REF[f]["orchidclip"]["A"], REF[f]["orchidclip"]["perm_q95"], COLOR[f], REF[f]["verdict"])
    for f in LIP
]
