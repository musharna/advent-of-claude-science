"""Coerulea photos vs each comparison group, scored on every form direction (exploratory).
Mean over species of the pairwise ranking probability; species need >= 5 photos on both sides.
Reads ../fig/photo_scores.csv, writes other_directions.json. Run: python other_directions.py"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

HERE = Path(__file__).resolve().parent
GROUPS = {
    "plain": ["plain", "tipo"],
    "alba+semialba": ["alba", "semialba"],
    "alba": ["alba"],
    "semialba": ["semialba"],
}
DIRECTIONS = ["coerulea", "alba", "semialba", "rubra", "suave", "flammea", "striata"]


def ranking(a, b):
    return mannwhitneyu(a, b).statistic / (len(a) * len(b))


assert ranking([2, 3], [0, 1]) == 1 and ranking([0, 1], [2, 3]) == 0

photos = pd.read_csv(HERE.parent / "fig" / "photo_scores.csv", low_memory=False)
rng = np.random.default_rng(1)
out = {}
for group, forms in GROUPS.items():
    per_species = {}
    for species, rows in photos.groupby("species"):
        blue = rows[rows.form == "coerulea"]
        other = rows[rows.form.isin(forms)]
        if min(len(blue), len(other)) >= 5:
            per_species[species] = {d: ranking(blue[f"s_{d}"], other[f"s_{d}"]) for d in DIRECTIONS}
    table = pd.DataFrame(per_species).T
    picks = rng.integers(0, len(table), (5000, len(table)))
    out[group] = {"n_species": len(table)}
    for d in DIRECTIONS:
        lead = (table["coerulea"] - table[d]).to_numpy()
        ci = np.percentile(lead[picks].mean(1), [2.5, 97.5])
        out[group][d] = {
            "A": round(table[d].mean(), 3),
            "coerulea_lead_ci_species": [round(x, 3) for x in ci],
        }
(HERE / "other_directions.json").write_text(json.dumps(out, indent=1) + "\n")
