"""Does a pressed flower's color tell its living color? Kernel ridge regression from pressed to living Lab,
each genus predicted by a filter that never saw it, against three simpler guesses.
In: pairs.csv. Run: python analyze.py > result.txt   (2 minutes)"""

import csv
import os

import numpy as np
from skimage.color import deltaE_ciede2000 as error
from sklearn.neighbors import KNeighborsClassifier

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = [(ridge, gamma) for ridge in (0.3, 1, 3, 10) for gamma in (0.03, 0.1, 0.3, 1)]


def fit_predict(X, Y, Z, ridge, gamma):
    mean, sd = X.mean(0), X.std(0) + 1e-6
    X, Z = (X - mean) / sd, (Z - mean) / sd
    K = np.exp(-gamma * ((X[:, None] - X[None]) ** 2).sum(2))
    k = np.exp(-gamma * ((Z[:, None] - X[None]) ** 2).sum(2))
    return k @ np.linalg.solve(K + ridge * np.eye(len(X)), Y - Y.mean(0)) + Y.mean(0)


def best_single(Y):
    """The one color with the lowest mean error to all of Y."""
    colors = np.vstack([Y, Y.mean(0), np.median(Y, 0)])
    return colors[np.argmin([error(np.repeat(c[None], len(Y), 0), Y).mean() for c in colors])]


def predict(X, Y, genus, inner=5):
    """The filter, the best single color and the average color, each made without the genus it is used on."""
    rng = np.random.default_rng(0)
    guess, single, average = np.zeros_like(Y), np.zeros_like(Y), np.zeros_like(Y)
    for g in np.unique(genus):
        out = genus == g
        x, y, others = X[~out], Y[~out], genus[~out]
        names = rng.permutation(np.unique(others))
        folds = [np.isin(others, part) for part in np.array_split(names, min(inner, len(names)))]
        scores = [
            np.mean([error(fit_predict(x[~f], y[~f], x[f], *s), y[f]).mean() for f in folds])
            for s in SETTINGS
        ]
        guess[out] = fit_predict(x, y, X[out], *SETTINGS[int(np.argmin(scores))])
        single[out], average[out] = best_single(y), y.mean(0)
    return guess, single, average


def sign_flip(gain, genus, rng, n=10000):
    """p value for a mean gain above zero, flipping the sign of whole genera."""
    sums = np.array([gain[genus == g].sum() for g in np.unique(genus)])
    hits = sum((sums * rng.choice([-1, 1], len(sums))).sum() >= sums.sum() for _ in range(n))
    return (1 + hits) / (n + 1)


def color_group(lab):
    """white, yellow, orange-red, pink or purple-blue."""
    chroma = np.hypot(lab[:, 1], lab[:, 2])
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    white = (chroma < 15) | ((chroma < 22) & (lab[:, 0] > 82))
    yellow, orange = (hue >= 72) & (hue < 130), (hue >= 25) & (hue < 72)
    pink = (hue >= 325) | (hue < 25)
    return np.select(
        [white, yellow, orange, pink], ["white", "yellow", "orange-red", "pink"], "purple-blue"
    )


def group_test(X, Y, genus, rng):
    truth = color_group(Y)
    called, common = np.empty(len(Y), object), np.empty(len(Y), object)
    for g in np.unique(genus):
        out = genus == g
        mean, sd = X[~out].mean(0), X[~out].std(0)
        near = KNeighborsClassifier(9).fit((X[~out] - mean) / sd, truth[~out])
        called[out] = near.predict((X[out] - mean) / sd)
        names, count = np.unique(truth[~out], return_counts=True)
        common[out] = names[count.argmax()]
    right, base = (called == truth).astype(float), common == truth
    p = sign_flip(right - base, genus, rng)
    print(
        f"color group right {right.mean():.2f}, always the most common {base.mean():.2f}, p {p:.4f}"
    )


def compare(name, X, Y, genus, rng):
    guess, single, average = predict(X, Y, genus)
    e, s, m, x = (error(v, Y) for v in (guess, single, average, X))
    print(f"\n{name}: {len(Y)} pairs, {len(np.unique(genus))} genera")
    print(f"mean error: filter {e.mean():.1f}, best single color {s.mean():.1f}, ", end="")
    print(f"pressed color as is {x.mean():.1f}, average color {m.mean():.1f}")
    cut = 1 - e.mean() / min(s.mean(), m.mean(), x.mean())
    print(f"{100 * cut:.0f}% below the best other guess; ", end="")
    print(f"closer than the pressed color for {(e < x).sum()} of {len(Y)}")
    return e, s, m, x


def named_colors(rows, X, genus, rng):
    """What pressed tan or pale yellow, and pressed bright yellow, had been alive."""
    chroma = np.hypot(X[:, 1], X[:, 2])
    hue = np.degrees(np.arctan2(X[:, 2], X[:, 1])) % 360
    yellowish = (hue >= 60) & (hue < 115)
    name = np.array([r["named"] for r in rows])
    for label, pick in (
        ("tan or pale yellow", yellowish & (chroma >= 10) & (chroma < 40)),
        ("bright yellow", yellowish & (chroma >= 40)),
    ):
        words, count = np.unique(name[pick], return_counts=True)
        found = ", ".join(f"{c} {w}" for w, c in sorted(zip(words, count), key=lambda p: -p[1]))
        print(f"pressed {label}: {pick.sum()} flowers; alive: {found}")
        if len(words) > 1:
            n, g = name[pick], genus[pick]
            u, share = np.unique(g), []
            for _ in range(5000):
                i = np.concatenate([np.flatnonzero(g == q) for q in rng.choice(u, len(u))])
                share.append(((n[i] == "white").mean(), (n[i] == "yellow").mean()))
            low, high = np.quantile(share, [0.025, 0.975], axis=0)
            print(f"  white {100 * low[0]:.0f} to {100 * high[0]:.0f}%, ", end="")
            print(f"yellow {100 * low[1]:.0f} to {100 * high[1]:.0f}% (95%, genera resampled)")


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, "pairs.csv"))))

    def lab(kind, subset):
        return np.array([[float(r[f"{kind}_{c}"]) for c in "Lab"] for r in subset])

    rng = np.random.default_rng(7)
    X, Y = lab("pressed", rows), lab("living", rows)
    genus = np.array([r["genus"] for r in rows])
    e, s, m, x = compare("All pairs (main test)", X, Y, genus, rng)
    p = [sign_flip(v - e, genus, rng) for v in (s, m, x)]
    print(f"p: best single {p[0]:.4f}, average {p[1]:.4f}, pressed {p[2]:.4f}")
    group_test(X, Y, genus, rng)
    mixed = []
    for _ in range(20):
        i = rng.permutation(len(Y))
        mixed.append(error(predict(X[i], Y, genus, inner=3)[0], Y).mean())
    print(f"control, pairs shuffled: {np.mean(mixed):.1f} ({min(mixed):.1f} to {max(mixed):.1f})")

    rows = [r for r in rows if r["kept"] == "1"]
    X, Y = lab("pressed", rows), lab("living", rows)
    genus = np.array([r["genus"] for r in rows])
    rng = np.random.default_rng(7)
    e, s, m, x = compare("Without the 16 bad pairs (used in the video)", X, Y, genus, rng)
    p = [sign_flip(v - e, genus, rng) for v in (s, x)]
    print(f"p: best single {p[0]:.4f}, pressed {p[1]:.4f}")
    group = color_group(Y)
    for g in np.unique(group):
        q = group == g
        print(f"  {g}: {q.sum()} flowers, pressed {x[q].mean():.1f}, filter {e[q].mean():.1f}")
    named_colors(rows, X, genus, np.random.default_rng(0))


if __name__ == "__main__":
    main()
