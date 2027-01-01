"""Balanced accuracy with 95% CI per axis and feature, Flickr cross-validation (U2b rule B) and held-out judged
photos, plus the flower-only color model (audit/*_svm.json, held-out only).
Output: fig/accuracy.csv. Run from day11-purpurata-forms/: python fig/make_csv.py"""

import csv
import json

U = json.load(open("results/results_U2bB.json"))["primary"]
C = json.load(open("results/results_confirm.json"))["axes"]
AX = {"lipcolor": "C. purpurata lip color", "petal": "C. purpurata petal pattern",
      "icolor": "C. intermedia color", "ipattern": "C. intermedia pattern"}
FE = {"orchidclip": "OrchidCLIP", "bioclip2": "BioCLIP 2", "hist_global": "color, whole photo",
      "hist_grid": "color, 3x3 grid"}
FLOWER = json.load(open("audit/fair_color_svm.json")) | json.load(open("audit/fair_pattern_svm.json"))
with open("fig/accuracy.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["axis", "feature", "test", "ba", "lo", "hi", "chance"])
    for ax, an in AX.items():
        for f, fn in FE.items():
            for test, r in (("Flickr, cross-validated", U[ax]), ("award, show and garden plants, held out", C[ax])):
                w.writerow([an, fn, test, r[f]["ba"], *r[f]["ci"], C[ax]["chance"]])
        r = FLOWER[ax]["fg_hist_hgb"]
        w.writerow([an, "color, flower only", "award, show and garden plants, held out", r["ba"], *r["ci"], C[ax]["chance"]])
