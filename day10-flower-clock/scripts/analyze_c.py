"""PREREG C analysis: early edge (10th percentile of d) vs Linnaeus's opening time (main), late edge (90th) vs
closing time (secondary), on fresh photos; controls first. Also reports B's midpoint test on these photos and
edges on B and C photos pooled. Run from flower-clock: python3 -I analyze_c.py [data folder] [output] -> results_c.json"""

import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I drops the script dir
from analyze_lib import SINGLE_OPEN, hours, null_rows, paired, spearman

RNG = np.random.default_rng(20261211)
E = lambda d: float(np.percentile(d, 10))
L = lambda d: float(np.percentile(d, 90))
M = lambda d: float(np.mean(d))


def load(folder):
    out = {}
    for f in sorted(glob.glob(folder + "/*.json")):
        v = json.load(open(f))
        out[v["name"]] = v
    return out


def boot(d, stat, n=2000):
    b = [stat(d[RNG.integers(0, len(d), len(d))]) for _ in range(n)]
    return stat(d), [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def rho_ci(sp, key, stat):
    """Spearman of truth vs stat(d); bootstrap species, and photos within each species."""
    sp = [s for s in sp if s[key] is not None]
    t = np.array([s[key] for s in sp])
    r = spearman(t, [stat(s["d"]) for s in sp])
    draws = []
    for _ in range(2000):
        idx = RNG.integers(0, len(sp), len(sp))
        v = [
            stat(sp[i]["d"][RNG.integers(0, len(sp[i]["d"]), len(sp[i]["d"]))])
            for i in idx
        ]
        draws.append(spearman(t[idx], v))
    ci = [float(np.nanpercentile(draws, 2.5)), float(np.nanpercentile(draws, 97.5))]
    return dict(rho=r, ci=ci, n=len(sp))


def verdict(m):
    if m["rho"] >= 0.40 and m["ci"][0] > 0:
        return "CLOCK HOLDS"
    return "NO CLOCK" if m["ci"][1] < 0.20 else "UNCLEAR"


def species(shift):
    sp = []
    for n, row in table.items():
        if n not in shift or len(shift[n]) < 50:
            continue
        o, c = hours(row["time_text"])
        if c is None and int(row["row"]) not in SINGLE_OPEN:
            o = None  # a lone afternoon/evening value: opening or closing is not stated
        mid = (o + c) / 2 if o is not None and c is not None else None
        sp.append(
            dict(name=n, row=int(row["row"]), open=o, close=c, mid=mid, d=shift[n])
        )
    return sp


table = {r["modern_name"]: r for r in csv.DictReader(open("data/linnaeus_1751.csv"))}
DATA = sys.argv[1] if len(sys.argv) > 1 else "data/pairs_c"
OUT = sys.argv[2] if len(sys.argv) > 2 else "results_c.json"
data = load(DATA)
shift = {n: paired(v["rows"]) for n, v in data.items()}
out = dict(n_photos={n: len(d) for n, d in shift.items()})

# controls
all_rows = [r for v in data.values() for r in v["rows"]]
null = paired(null_rows(all_rows, RNG))
planted = paired(null_rows(all_rows, RNG, weight=lambda h: np.exp(-((h - 8) ** 2) / 8)))
late = paired(null_rows(all_rows, RNG, weight=lambda h: np.exp(-((h - 16) ** 2) / 8)))
e_null = E(null)
ctl = dict(
    null_E=e_null,
    tragopogon_E=boot(shift["Tragopogon pratensis"], E),
    mirabilis_E=boot(shift["Mirabilis jalapa"], E),
    null_mean=boot(null, M),
    planted_E=E(planted),
    planted_late_E=E(late),  # replaces Mirabilis as control 2 (PREREG C, revision 1)
    n_null=len(null),
    n_planted=len(planted),
)
ok = (
    ctl["tragopogon_E"][1][1] < e_null
    and ctl["planted_late_E"] >= e_null + 1
    and ctl["null_mean"][1][0] <= 0 <= ctl["null_mean"][1][1]
    and ctl["planted_E"] <= e_null - 1
)
out["controls"] = dict(**ctl, pass_=ok)
print(json.dumps(out["controls"]), flush=True)

if ok:
    sp = species(shift)
    out["main"] = rho_ci(sp, "open", E)
    out["main"]["verdict"] = verdict(out["main"])
    out["secondary_close"] = rho_ci(sp, "close", L)
    out["replication_mid_mean"] = rho_ci(sp, "mid", M)
    b = {n: paired(v["rows"]) for n, v in load("data/pairs_flowering").items()}
    pooled = species(
        {n: np.concatenate([d, b[n]]) if n in b else d for n, d in shift.items()}
    )
    out["pooled_open_E"] = rho_ci(pooled, "open", E)
    out["pooled_close_L"] = rho_ci(pooled, "close", L)
    out["species"] = [
        dict(
            {k: s[k] for k in ("name", "row", "open", "close", "mid")},
            n=len(s["d"]),
            E=boot(s["d"], E, 1000),
            L=boot(s["d"], L, 1000),
            mean=boot(s["d"], M, 1000),
        )
        for s in sp
    ]
    keys = (
        "main",
        "secondary_close",
        "replication_mid_mean",
        "pooled_open_E",
        "pooled_close_L",
    )
    print(json.dumps({k: out[k] for k in keys}, indent=1))
json.dump(out, open(OUT, "w"), indent=1)
