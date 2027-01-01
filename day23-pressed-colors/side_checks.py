"""Checks behind three numbers and one cutoff in README.md: a straight-line rule, another plant of the same species as
the guide, the difference between two photos of one record, and where "bright yellow" starts.
In: pairs.csv, living_photos.csv. Run: python side_checks.py > side_checks.txt   (under 1 minute)"""

import csv
import itertools
import os
from collections import Counter, defaultdict

import numpy as np
from analyze import error, predict

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    return list(csv.DictReader(open(os.path.join(HERE, name))))


def lab(rows, prefix=""):
    return np.array([[float(r[prefix + c]) for c in "Lab"] for r in rows])


def straight_line(X, Y, genus):
    """Least squares from pressed to living Lab, each genus predicted without itself."""
    guess = np.zeros_like(Y)
    for g in np.unique(genus):
        out = genus == g
        A = np.column_stack([np.ones(len(X)), X])
        guess[out] = A[out] @ np.linalg.lstsq(A[~out], Y[~out], rcond=None)[0]
    return guess


def main():
    rows = read("pairs.csv")
    X, Y = lab(rows, "pressed_"), lab(rows, "living_")
    genus = np.array([r["genus"] for r in rows])
    species = np.array([r["species"] for r in rows])
    print(f"straight line, {len(rows)} pairs: mean error {error(straight_line(X, Y, genus), Y).mean():.1f}")

    filter_error = error(predict(X, Y, genus)[0], Y)
    others = [(species == s) & (np.arange(len(rows)) != i) for i, s in enumerate(species)]
    twice = [i for i, o in enumerate(others) if o.any()]
    mate_error = [float(error(np.median(Y[others[i]], 0), Y[i])) for i in twice]
    print(f"species with another plant in the set, {len(twice)} pairs: ", end="")
    print(f"that plant's color {np.mean(mate_error):.1f}, filter {filter_error[twice].mean():.1f}")

    photos = defaultdict(list)
    for r, color in zip(p := read("living_photos.csv"), lab(p)):
        photos[r["picture"].split("_")[0]].append(color)
    gaps = [float(error(a, b)) for v in photos.values() for a, b in itertools.combinations(v, 2)]
    print(f"two photos of one record, {len(gaps)} photo pairs: mean {np.mean(gaps):.1f}, ", end="")
    print(f"median {np.median(gaps):.1f}")

    kept = [r for r in rows if r["kept"] == "1"]
    X = lab(kept, "pressed_")
    chroma, hue = np.hypot(X[:, 1], X[:, 2]), np.degrees(np.arctan2(X[:, 2], X[:, 1])) % 360
    named = np.array([r["named"] for r in kept])
    yellowish = (hue >= 60) & (hue < 115) & (chroma >= 10)
    for cut in (30, 35, 40, 45, 50):
        pale, bright = Counter(named[yellowish & (chroma < cut)]), Counter(named[yellowish & (chroma >= cut)])
        print(f"bright yellow from chroma {cut}: {bright['yellow']} of {bright.total()} had been yellow; ", end="")
        print(f"of {pale.total()} paler ones, {pale['white']} white and {pale['yellow']} yellow")


if __name__ == "__main__":
    main()
