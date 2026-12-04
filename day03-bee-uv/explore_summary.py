"""Summarizes out/explore/scores.csv; writes out/explore/summary.txt.
Usage: python explore_summary.py"""

import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "explore")
BASES = ["brightness", "color_only", "position_only"]


def main():
    s = pd.read_csv(os.path.join(OUT, "scores.csv"))
    s["test"] = s.run.str[0]
    lines = []
    for variant, v in s.groupby("variant", sort=False):
        n_seeds = v.seed.nunique()
        lines.append(f"== {variant} ({n_seeds} seeds) ==")
        flip = True
        for test, t in v.groupby("test"):
            per = t.groupby("id")[
                ["unet"] + BASES
            ].mean()  # per photo, averaged over seeds
            n = len(per)
            seed_meds = t.groupby("seed").unet.median()
            wins = int((per.unet > per.brightness).sum())
            med = per.median()
            lines.append(
                f"Test {test}: {n} photos; median r model {med.unet:.2f}, brightness "
                f"{med.brightness:.2f}, color {med.color_only:.2f}, position {med.position_only:.2f}; "
                f"model beats brightness {wins}/{n}; seed medians "
                f"{seed_meds.min():.2f}-{seed_meds.max():.2f}"
            )
            flip &= med.unet >= med.brightness and wins > n / 2
            need = math.ceil((9 / 13 if test == "A" else 2 / 3) * n)
            beats_all = int((per.unet.values[:, None] > per[BASES].values).all(1).sum())
            margin = med.unet - med[BASES].max()
            sees = med.unet >= 0.5 and margin >= 0.1 and beats_all >= need
            word = "sees" if sees else ("does not" if margin < 0.1 else "partly")
            lines.append(
                f"  original rule: {word} (margin {margin:+.2f}, beats all {beats_all}/{need})"
            )
            # bullseye: sign agreement with the real UV, photos with |true| >= 0.1
            b = t.groupby("id")[
                [c for c in t.columns if c.endswith("_bullseye")]
            ].mean()
            b = b[b.true_bullseye.abs() >= 0.1]
            agree = {
                k: int((np.sign(b[k + "_bullseye"]) == np.sign(b.true_bullseye)).sum())
                for k in ["unet"] + BASES
            }
            lines.append(
                f"  bullseye sign agrees ({len(b)} photos with a clear center-rim difference): "
                + ", ".join(f"{k} {a}" for k, a in agree.items())
            )
        lines.append(f"FLIP: {'yes' if flip else 'no'}")
        lines.append("")
    text = "\n".join(lines)
    print(text)
    open(os.path.join(OUT, "summary.txt"), "w").write(text + "\n")


if __name__ == "__main__":
    main()
