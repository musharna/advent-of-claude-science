"""PREREG analysis: per-species shift (photo solar hour minus mean of same-month neighbors within 25 km), controls,
then Spearman of shift vs Linnaeus's midpoint (main) and opening time (secondary).
Run from flower-clock: python3 -I analyze.py [--flowering] -> results[_b].json"""

import csv
import glob
import json
import re
import sys

import numpy as np

B = "--flowering" in sys.argv  # PREREG B
RNG = np.random.default_rng(20261210 if B else 20261209)
LO, HI = 3.0, 22.0
SINGLE_OPEN = {1, 2, 3, 4, 5, 13, 18, 28, 30, 31}  # lone morning values, read as opening (PREREG)


def hours(txt):
    """Linnaeus time text -> (open, close); 'a•b' -> mean, lone '•' marks dropped, '/' separates."""

    def one(s):
        s = s.strip()
        if not s:
            return None
        parts = [p for p in re.split(r"•", s) if p.strip()]
        v = [float(p) for p in parts]
        if len(v) == 2 and v[1] == 30:  # "6•30" = 6:30
            return v[0] + 0.5
        return sum(v) / len(v)

    a, _, b = txt.partition("/")
    return one(a), one(b)


def paired(rows):
    """Per-photo d = h - mean(neighbor h), both within LO..HI, at least 10 neighbors."""
    d = []
    for r in rows:
        nb = [h for _, h in r["nb"] if LO <= h <= HI]
        if LO <= r["h"] <= HI and len(nb) >= 10:
            d.append(r["h"] - np.mean(nb))
    return np.array(d)


def null_rows(rows, rng, weight=None):
    """One neighbor per photo stands in as the photo; optional keep-weight on its hour (planted control)."""
    out = []
    for r in rows:
        nb = [(i, h) for i, h in r["nb"] if LO <= h <= HI]
        if len(nb) < 11:
            continue
        k = rng.integers(len(nb))
        if weight is not None and rng.random() > weight(nb[k][1]):
            continue
        out.append(dict(h=nb[k][1], nb=nb[:k] + nb[k + 1 :]))
    return out


def ci(x, n=2000):
    b = x[RNG.integers(0, len(x), (n, len(x)))].mean(1)
    return float(x.mean()), [
        float(np.percentile(b, 2.5)),
        float(np.percentile(b, 97.5)),
    ]


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def rho_ci(sp, key):
    """Spearman of truth vs shift; bootstrap species, and photos within each species."""
    sp = [s for s in sp if s[key] is not None]
    t = np.array([s[key] for s in sp])
    r = spearman(t, [s["d"].mean() for s in sp])
    draws = []
    for _ in range(2000):
        idx = RNG.integers(0, len(sp), len(sp))
        sh = [
            sp[i]["d"][RNG.integers(0, len(sp[i]["d"]), len(sp[i]["d"]))].mean()
            for i in idx
        ]
        draws.append(spearman(t[idx], sh))
    return dict(
        rho=r,
        ci=[float(np.nanpercentile(draws, 2.5)), float(np.nanpercentile(draws, 97.5))],
        n=len(sp),
    )


table = {r["modern_name"]: r for r in csv.DictReader(open("data/linnaeus_1751.csv"))}
data = {
    json.load(open(f))["name"]: json.load(open(f))
    for f in sorted(glob.glob(("data/pairs_flowering" if B else "data/pairs") + "/*.json"))
}
shift = {n: paired(v["rows"]) for n, v in data.items()}
out = dict(n_photos={n: len(d) for n, d in shift.items()})

# controls
c1 = {n: ci(shift[n]) for n in ("Tragopogon pratensis", "Mirabilis jalapa")}
all_rows = [r for v in data.values() for r in v["rows"]]
null = paired(null_rows(all_rows, RNG))
planted = paired(null_rows(all_rows, RNG, weight=lambda h: np.exp(-((h - 8) ** 2) / 8)))
ctl = dict(
    tragopogon=c1["Tragopogon pratensis"],
    mirabilis=c1["Mirabilis jalapa"],
    null=ci(null),
    planted=ci(planted),
    n_null=len(null),
    n_planted=len(planted),
)
ok = (
    ctl["tragopogon"][1][1] < 0
    and ctl["mirabilis"][1][0] > 0
    and ctl["null"][1][0] <= 0 <= ctl["null"][1][1]
    and ctl["planted"][0] <= -1
)
out["controls"] = dict(**ctl, pass_=ok)
print(json.dumps(out["controls"]), flush=True)

if ok:
    sp = []
    for n, row in table.items():
        if n not in shift or len(shift[n]) < 50:
            continue
        o, c = hours(row["time_text"])
        if c is None and int(row["row"]) not in SINGLE_OPEN:
            o = None  # a lone afternoon/evening value: opening or closing is not stated
        sp.append(
            dict(
                name=n,
                row=int(row["row"]),
                open=o,
                close=c,
                d=shift[n],
                mid=(o + c) / 2 if o is not None and c is not None else None,
            )
        )
    m = rho_ci(sp, "mid")
    m["verdict"] = (
        "CLOCK HOLDS"
        if m["rho"] >= 0.40 and m["ci"][0] > 0
        else "NO CLOCK"
        if m["ci"][1] < 0.20
        else "UNCLEAR"
    )
    out["main"] = m
    out["secondary_open"] = rho_ci(sp, "open")
    out["species"] = [
        dict(
            name=s["name"],
            row=s["row"],
            open=s["open"],
            close=s["close"],
            mid=s["mid"],
            n=len(s["d"]),
            shift=ci(s["d"], 1000),
        )
        for s in sp
    ]
    out["extra"] = {
        n: ci(shift[n], 1000)
        for n in ("Oenothera biennis", "Ipomoea purpurea")
        if len(shift.get(n, [])) >= 50
    }
    print(
        json.dumps({k: out[k] for k in ("main", "secondary_open", "extra")}, indent=1)
    )
json.dump(out, open("results_b.json" if B else "results.json", "w"), indent=1)
