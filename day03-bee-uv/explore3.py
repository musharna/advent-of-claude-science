"""Checks chosen after the main result, round 3: brightness plus a radial UV profile predicted from
the flower's colors by kNN or ridge regression. CPU only. Reuses train.py and explore2.py.
Output: out/explore3/scores.csv, out/explore3/summary.txt.
Usage: python explore3.py"""

import os

import numpy as np
import pandas as pd
from scipy.stats import binomtest

import explore2 as X
import train as T

OUT = os.path.join(T.HERE, "out", "explore3")
BINS = np.linspace(0, 2, 21)


def bins_of(m):
    return np.clip(np.digitize(T.radial(m), BINS) - 1, 0, 19)


def features(d):
    v, m = d["vis"], d["mask"]
    rd = T.radial(m)
    parts = [m, m & (rd < 0.4), m & (rd > 0.6)]
    return np.concatenate(
        [v[:, p].mean(1) if p.any() else v[:, m].mean(1) for p in parts]
    )


def profile(d, target_fn):
    m = d["mask"]
    dev = T.standardize(target_fn(d), m) - T.standardize(d["vis"].mean(0), m)
    b = bins_of(m)
    return np.array(
        [
            dev[m & (b == k)].mean() if (m & (b == k)).any() else np.nan
            for k in range(20)
        ]
    )


def knn(Ftr, Ptr, Fte, k=5):
    out = []
    for f in Fte:
        near = np.argsort(((Ftr - f) ** 2).sum(1))[:k]
        out.append(np.nan_to_num(np.nanmean(Ptr[near], 0)))
    return np.array(out)


def ridge(Ftr, Ptr, Fte):
    P = np.nan_to_num(Ptr - np.nanmean(Ptr, 0)) + np.nan_to_num(np.nanmean(Ptr, 0))
    A = np.c_[np.ones(len(Ftr)), Ftr]

    def solve(A, y, lam):
        reg = lam * np.eye(A.shape[1])
        reg[0, 0] = 0
        return np.linalg.solve(A.T @ A + reg, A.T @ y)

    best, best_err = None, np.inf
    for lam in (0.1, 1, 10, 100):
        err = 0
        for i in range(len(A)):
            keep = np.arange(len(A)) != i
            err += ((A[i] @ solve(A[keep], P[keep], lam) - P[i]) ** 2).sum()
        if err < best_err:
            best, best_err = lam, err
    return np.c_[np.ones(len(Fte)), Fte] @ solve(A, P, best)


def run(name, train, test, target_fn, model, shuffle=False):
    Ftr = np.array([features(d) for d in train])
    mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
    Ftr = (Ftr - mu) / sd
    if shuffle:
        Ftr = Ftr[np.random.default_rng(1).permutation(len(Ftr))]
    Ptr = np.array([profile(d, target_fn) for d in train])
    Fte = (np.array([features(d) for d in test]) - mu) / sd
    prof = (knn if model == "knn" else ridge)(Ftr, Ptr, Fte)
    preds = [
        T.standardize(d["vis"].mean(0), d["mask"]) + p[bins_of(d["mask"])]
        for d, p in zip(test, prof)
    ]
    exp = "planted" if target_fn is X.yellow_center else "real"
    rows = X.score(
        exp,
        model + ("_shuffled" if shuffle else ""),
        0,
        1,
        name,
        train,
        test,
        preds,
        target_fn,
    )
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    data = T.prepare()
    com = [d for d in data if d["source"] == "commons"]
    u4p = [d for d in data if d["source"] == "uv4plants"]
    fs = T.folds(com)
    bs = [
        (
            f"B{k}",
            [d for d in com if d["genus"] not in f],
            [d for d in com if d["genus"] in f],
        )
        for k, f in enumerate(fs)
    ]
    rows = []
    for model in ("knn", "ridge"):
        for name, tr, te in bs:
            rows += run(name, tr, te, X.yellow_center, model)
            rows += run(name, tr, te, X.real, model)
            rows += run(name, tr, te, X.real, model, shuffle=True)
        rows += run("A", com, u4p, X.real, model)
    s = pd.DataFrame(rows)
    s.to_csv(os.path.join(OUT, "scores.csv"), index=False)
    s["test"] = s.run.str[0]
    lines = []
    for model in ("knn", "ridge"):
        p = s[(s.experiment == "planted") & (s.variant == model) & s.yellow]
        gate = p.unet_added.median()
        lines.append(f"== {model} ==")
        lines.append(
            f"planted, {len(p)} yellow test flowers: added-pattern r {gate:.2f} "
            f"({'passes' if gate >= 0.5 else 'fails'} the 0.5 gate); "
            f"r {p.unet.median():.2f} vs brightness {p.brightness.median():.2f}, "
            f"wins {(p.unet > p.brightness).sum()}/{len(p)}"
        )
        flip = True
        for variant in (model, model + "_shuffled"):
            for t, g in s[(s.experiment == "real") & (s.variant == variant)].groupby(
                "test"
            ):
                n, w = len(g), int((g.unet > g.brightness).sum())
                lines.append(
                    f"{variant} Test {t}: r {g.unet.median():.2f} vs brightness "
                    f"{g.brightness.median():.2f}, wins {w}/{n} (sign test p "
                    f"{binomtest(w, n).pvalue:.3f}); added-pattern r {g.unet_added.median():.2f}"
                )
                if variant == model:
                    flip &= g.unet.median() >= g.brightness.median() and w > n / 2
        lines.append(
            f"FLIP: {'yes' if flip and gate >= 0.5 else 'no'}"
            + ("" if gate >= 0.5 else " (failed planted gate)")
        )
    text = "\n".join(lines)
    print(text)
    open(os.path.join(OUT, "summary.txt"), "w").write(text + "\n")


if __name__ == "__main__":
    main()
