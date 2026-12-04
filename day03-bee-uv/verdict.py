"""Applies the verdict rule and controls (README, Methods) to the scores from train.py.
Input: out/scores.csv. Output: out/summary.txt. Usage: python verdict.py [scores.csv]"""

import csv
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASES = ("brightness", "color_only", "position_only")


def verdict(rows, need):
    """rows: one per test photo (unet and baseline r). need: wins needed over each baseline."""
    unet = np.median([r["unet"] for r in rows])
    base = {b: np.median([r[b] for r in rows]) for b in BASES}
    wins = {b: sum(r["unet"] > r[b] for r in rows) for b in BASES}
    margin = unet - max(base.values())
    if unet >= 0.5 and margin >= 0.1 and all(w >= need for w in wins.values()):
        word = "sees UV patterns"
    elif margin < 0.1:
        word = "does not"
    else:
        word = "partly"
    lines = [
        f"  photos {len(rows)}; median r: U-Net {unet:.2f}, "
        + ", ".join(f"{b} {v:.2f}" for b, v in base.items()),
        "  U-Net beats: "
        + ", ".join(f"{b} in {w}/{len(rows)}" for b, w in wins.items())
        + f" (needs {need})",
        f"  margin over best baseline {margin:+.2f} -> {word}",
    ]
    return word, lines


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "scores.csv")
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in ("unet", "align") + BASES:
            r[k] = float(r[k])
    test_a = [r for r in rows if r["run"] == "A"]
    test_b = [r for r in rows if r["run"][:1] == "B" and r["run"][1:].isdigit()]
    planted = [r for r in rows if r["run"].startswith("planted")]
    shuffled = [r for r in rows if r["run"].startswith("shuffled")]
    out = []
    for name, rs, frac in (
        ("Test A (Commons -> uv4plants)", test_a, 9 / 13),
        ("Test B (Commons, genus held out)", test_b, 2 / 3),
    ):
        for label, sub in (
            ("all pairs", rs),
            ("alignment 0.5+", [r for r in rs if r["align"] >= 0.5]),
        ):
            if not sub:
                out.append(f"{name}, {label}: no photos")
                continue
            word, lines = verdict(sub, math.ceil(frac * len(sub)))
            out += [f"{name}, {label}: {word}"] + lines
    pl = np.median([r["unet"] for r in planted])
    out.append(
        f"Control planted pattern: median r {pl:.2f} over {len(planted)} photos "
        f"(needs 0.80) -> {'pass' if pl >= 0.8 else 'FAIL'}"
    )
    sh = np.median([r["unet"] for r in shuffled])
    pos_b = np.median([r["position_only"] for r in test_b])
    out.append(
        f"Control shuffled pairs: median r {sh:.2f} over {len(shuffled)} photos, "
        f"position-only (Test B) "
        f"{pos_b:.2f} -> {'pass' if sh <= pos_b + 0.05 else 'FAIL'}"
    )
    out.append(
        "Alignment per pair: "
        + ", ".join(
            f"{r['id']} {r['align']:.2f}" for r in sorted(test_a + test_b, key=lambda r: r["align"])
        )
    )
    text = "\n".join(out) + "\n"
    open(os.path.join(HERE, "out", "summary.txt"), "w").write(text)
    print(text, end="")


if __name__ == "__main__":
    main()
