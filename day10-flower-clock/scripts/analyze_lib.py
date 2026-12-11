"""Helpers shared by analyze_c.py, copied verbatim from analyze.py."""

import re

import numpy as np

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


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])
