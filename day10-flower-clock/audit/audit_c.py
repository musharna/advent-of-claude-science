"""Adversarial checks on day10 C (opening hour vs early edge E). Read-only on the repo.
T1: season/latitude confound -- species-matched null edge (each species' own neighbors, leave-one-out) and sunrise.
T2: clade confound -- Spearman within Cichorieae and within the rest; within-clade permutation; drop Tragopogon.
Run from the day10 folder: python -I audit_c.py <out.json>"""

import json
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(540)
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import csv
import glob

import numpy as np
from analyze_lib import HI, LO, SINGLE_OPEN, hours, spearman

rng = np.random.default_rng(1216)
table = {r["modern_name"]: r for r in csv.DictReader(open("data/linnaeus_1751.csv"))}
CICH = {
    "Tragopogon pratensis",
    "Leontodon hispidus",
    "Picris echioides",
    "Cichorium intybus",
    "Crepis tectorum",
    "Reichardia tingitana",
    "Sonchus oleraceus",
    "Taraxacum",
    "Hieracium umbellatum",
    "Sonchus arvensis",
    "Scorzoneroides autumnalis",
    "Cicerbita alpina",
    "Lactuca sativa",
    "Hedypnois rhagadioloides",
    "Pilosella officinarum",
    "Hypochaeris glabra",
}


def sunrise(lat, month):
    doy = 30.4 * (month - 1) + 15
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365)
    c = np.clip(-np.tan(np.radians(lat)) * np.tan(dec), -1, 1)
    return 12 - np.degrees(np.arccos(c)) / 15


sp = []
for f in sorted(glob.glob("data/pairs_c/*.json")):
    v = json.load(open(f))
    n = v["name"]
    if n not in table:
        continue
    o, c = hours(table[n]["time_text"])
    if c is None and int(table[n]["row"]) not in SINGLE_OPEN:
        o = None
    d, nul, sr = [], [], []
    for r in v["rows"]:
        nb = np.array([h for _, h in r["nb"] if LO <= h <= HI])
        if not (LO <= r["h"] <= HI and len(nb) >= 10):
            continue
        d.append(r["h"] - nb.mean())
        loo = nb - (nb.sum() - nb) / (len(nb) - 1)  # each neighbor vs the others
        nul.append(loo)
        sr.append(sunrise(r["lat"], r["month"]))
    if len(d) < 50 or o is None:
        continue
    sp.append(dict(name=n, open=o, d=np.array(d), nul=nul, sr=np.array(sr)))

E = lambda x: float(np.percentile(x, 10))
t = np.array([s["open"] for s in sp])
Es = np.array([E(s["d"]) for s in sp])
En = np.array([E(np.concatenate(s["nul"])) for s in sp])
SR = np.array([np.median(s["sr"]) for s in sp])
Mn = np.array([s["d"].mean() for s in sp])


def boot(stat_fn, idx_pool, n=2000):
    draws = []
    for _ in range(n):
        idx = rng.choice(idx_pool, len(idx_pool))
        vals = []
        for i in idx:
            s = sp[i]
            k = rng.integers(0, len(s["d"]), len(s["d"]))
            vals.append(stat_fn(s, k))
        draws.append(spearman(t[idx], vals))
    return [float(np.nanpercentile(draws, 2.5)), float(np.nanpercentile(draws, 97.5))]


edge = lambda s, k: E(s["d"][k])
rel = lambda s, k: E(s["d"][k]) - E(np.concatenate([s["nul"][j] for j in k]))
allidx = np.arange(len(sp))
out = dict(n=len(sp))
out["T0_main_reproduced"] = dict(rho=spearman(t, Es), ci=boot(edge, allidx))
out["T1_open_vs_null_edge_only"] = dict(
    rho=spearman(t, En),
    ci=boot(lambda s, k: E(np.concatenate([s["nul"][j] for j in k])), allidx),
)
out["T1_open_vs_median_sunrise"] = spearman(t, SR)
out["T1_E_vs_median_sunrise"] = spearman(Es, SR)
out["T1_open_vs_E_minus_matched_null"] = dict(
    rho=spearman(t, Es - En), ci=boot(rel, allidx)
)
out["T1_open_vs_mean_shift"] = spearman(t, Mn)
ci = np.array([s["name"] in CICH for s in sp])
for lab, m in (("cichorieae", ci), ("other", ~ci)):
    ix = np.where(m)[0]
    out[f"T2_{lab}"] = dict(
        n=int(m.sum()),
        rho_E=spearman(t[ix], Es[ix]),
        ci_E=boot(edge, ix),
        rho_rel=spearman(t[ix], (Es - En)[ix]),
    )
out["T2_clade_indicator_vs_E"] = spearman(
    (~ci).astype(float) + 1e-9 * rng.random(len(sp)), Es
)
# within-clade permutation of opening hours: is the pooled rho beyond the clade split?
obs = spearman(t, Es)
perm = []
for _ in range(5000):
    tp = t.copy()
    for m in (ci, ~ci):
        tp[m] = rng.permutation(t[m])
    perm.append(spearman(tp, Es))
out["T2_within_clade_perm"] = dict(
    obs=obs, perm_mean=float(np.mean(perm)), p=float(np.mean(np.array(perm) >= obs))
)
keep = np.array([s["name"] != "Tragopogon pratensis" for s in sp])
out["T2_drop_tragopogon"] = spearman(t[keep], Es[keep])
out["table"] = [
    dict(
        name=s["name"],
        open=s["open"],
        E=round(e, 2),
        E_null_own=round(en, 2),
        rel_own=round(e - en, 2),
        sunrise=round(r, 2),
        cich=bool(c),
    )
    for s, e, en, r, c in zip(sp, Es, En, SR, ci)
]
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "table"}, indent=1))
for r in sorted(out["table"], key=lambda r: r["open"]):
    print(r)
