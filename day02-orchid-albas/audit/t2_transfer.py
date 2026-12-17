"""Day 2 audit, test 2: how much of the 118-species alba list did the white direction find, vs. the hue filter + eyes?
Uses Stage A (15 random photos/species, unbiased in w) from the published step4 outputs. Read-only."""

import csv
import json
import re
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(300)
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

O = Path("/home/mjarnold/collect/alba_2026-11/out")
L = json.load(open(O / "step4_list.json"))
M = json.load(open(O / "step4/step4_measures.json"))
R = json.load(open(O / "step4/step4_result.json"))
pig = set(R["pigmented"])
ok = lambda r: r.get("anth_frac") is not None and r["anth_frac"] == r["anth_frac"]
print(
    f"[control] pigmented species {len(pig)}, candidates {len(R['candidates'])} photos in {len(R['best_per_species'])} spp (published log: 378 / 2632 / 328)"
)
A = [
    (x, M[x["id"]])
    for x in L["A"]
    if x["binomial"] in pig and x["id"] in M and ok(M[x["id"]])
]
w = np.array([x["wpct"] for x, _ in A])
c = np.array([r["anth_frac"] <= 0.05 for _, r in A])
hi = w >= 0.75
print(
    f"Stage A (random 15/species) in pigmented spp: {len(A)} masked photos, {c.sum()} pigment-free (<=0.05)"
)
print(
    f"  pigment-free rate, w-pct>=0.75: {c[hi].mean():.4f} ({c[hi].sum()}/{hi.sum()}) | w-pct<0.75: {c[~hi].mean():.4f} ({c[~hi].sum()}/{(~hi).sum()}) | ratio {c[hi].mean() / max(c[~hi].mean(), 1e-9):.2f}"
)
print(f"  AUC of w-pct for pigment-free: {roc_auc_score(c, w):.3f}")
B = [
    (x, M[x["id"]])
    for b in pig
    for x in L["B"].get(b, [])
    if x["id"] in M and ok(M[x["id"]])
]
cb = np.array([r["anth_frac"] <= 0.05 for _, r in B])
print(
    f"Stage B (top quarter by w) in pigmented spp: {len(B)} photos, pigment-free rate {cb.mean():.4f}"
)
nB = sum(len(L["B"].get(b, [])) for b in pig)
nlow = 3 * nB
print(
    f"  unsearched bottom 3/4 ~ {nlow} photos x rate {c[~hi].mean():.4f} => ~{nlow * c[~hi].mean():.0f} pigment-free photos never screened (vs {cb.sum()} screened in top quarter)"
)
# the 118 confirmed: where did they sit on w, and was the white direction needed to reach them?
cand = {c_["path"]: c_ for c_ in R["candidates"]}
Aid = {x["id"] for x in L["A"]}
conf = list(csv.DictReader(open(O / "confirmed_forms.csv")))
wp = np.array(
    [cand[r["desktop_path"]]["wpct"] for r in conf if r["desktop_path"] in cand]
)
inA = [cand[r["desktop_path"]]["id"] in Aid for r in conf if r["desktop_path"] in cand]
print(
    f"confirmed {len(conf)} (matched to candidates {len(wp)}): w-pct quartiles {np.round(np.quantile(wp, [0.25, 0.5, 0.75]), 3).tolist()}, from Stage A random rows {sum(inA)}, with w-pct<0.75 {int((wp < 0.75).sum())}"
)
# reviewed verdicts vs w-pct (all three rounds)
cf = list(csv.DictReader(open(O / "hidden_forms_candidates.csv")))
byfile = {r["file"]: r for r in cf}
ver = [
    (float(r["model_white_rank_in_species"]), r["your_verdict"])
    for r in cf
    if r["your_verdict"] in ("real form", "junk")
]
ans = dict(
    re.match(r"(\d+) (\S)", t).groups()
    for t in open(O.parent / "meta/answers.txt")
    .read()
    .split(":", 1)[1]
    .strip()
    .split(" · ")
)
for i, o in enumerate(json.load(open(O / "review_prio_order.json"))):
    a = ans[str(i + 1)]
    if a in "RJ":
        ver.append(
            (
                float(byfile[o["file"]]["model_white_rank_in_species"]),
                "real form" if a == "R" else "junk",
            )
        )
v = np.array([p for p, _ in ver])
y = np.array([t == "real form" for _, t in ver])
print(
    f"reviewed R/J: {y.sum()} real, {(~y).sum()} junk; AUC of w-pct for real vs junk {roc_auc_score(y, v):.3f}; real rate w>=0.75 {y[v >= 0.75].mean():.2f} (n {int((v >= 0.75).sum())}), w<0.75 {y[v < 0.75].mean() if (v < 0.75).any() else float('nan'):.2f} (n {int((v < 0.75).sum())})"
)
