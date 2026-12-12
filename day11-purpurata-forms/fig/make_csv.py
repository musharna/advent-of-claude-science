"""Balanced accuracy with 95% CI per axis and feature, Flickr cross-validation (U2b rule B) and held-out judged
photos. Output: fig/accuracy.csv. Run from day11-purpurata-forms/: python fig/make_csv.py"""

import csv
import json

U = json.load(open("results/results_U2bB.json"))["primary"]
C = json.load(open("results/results_confirm.json"))["axes"]
AX = {"lipcolor": "C. purpurata lip color", "petal": "C. purpurata petal pattern",
      "icolor": "C. intermedia color", "ipattern": "C. intermedia pattern"}
FE = {"orchidclip": "OrchidCLIP", "bioclip2": "BioCLIP 2", "hist_global": "color histogram",
      "hist_grid": "3x3 grid histogram"}
with open("fig/accuracy.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["axis", "feature", "test", "ba", "lo", "hi", "chance"])
    for ax, an in AX.items():
        for f, fn in FE.items():
            for test, r in (("Flickr, cross-validated", U[ax]), ("judged plants, held out", C[ax])):
                w.writerow([an, fn, test, r[f]["ba"], *r[f]["ci"], C[ax]["chance"]])
