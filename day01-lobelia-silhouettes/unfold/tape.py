"""Tape and other pale junk in a sheet cutout: pixels within DE of the paper color in blobs at least
2*R+1 px and at most WIDE px wide. `delta(key)` gives each pixel's color distance from the paper.
Inputs: ../cutout/masks/A/<sheet>.png and the sheet photos. `clean(key)` -> (cleaned mask, junk mask).
Outputs: out/dejunk.csv (share of each cutout removed, all 27 sheets).
Usage: python tape.py report"""

import csv
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cutout"))
import cutout_score as d

DE, R, WIDE = 20.0, 4, 18


def delta(key):
    """Color distance of every sheet pixel from the paper, in the cutout's pixel frame."""
    ref = {d.ref_key(r): r for _, r in d.pairs()}[key]
    M = d.load_cut("A", key)
    rgb = np.array(
        Image.open(ref).convert("RGB").resize((M.shape[1], M.shape[0]), Image.LANCZOS)
    )
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab[..., 0] *= 100.0 / 255.0
    lab[..., 1:] -= 128.0
    near = cv2.dilate(M.astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
    far = cv2.dilate(M.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    ring = near & ~far  # paper close to the plant, so lighting matches
    paper = np.median(lab[ring], axis=0)
    return M, np.sqrt(((lab - paper) ** 2).sum(-1)), paper


def clean(key):
    M, de, _ = delta(key)
    pale = (M & (de < DE)).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * R + 1, 2 * R + 1))
    pale = cv2.morphologyEx(
        pale, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)
    )  # specks on the tape
    junk = (
        cv2.dilate(cv2.morphologyEx(pale, cv2.MORPH_OPEN, k), np.ones((3, 3), np.uint8))
        > 0
    )
    junk &= M
    # tape is narrow: a pale blob wider than WIDE px is a pale leaf or petal, as on L. spicata
    lab, n = ndi.label(junk)
    if n:
        dt = cv2.distanceTransform(junk.astype(np.uint8), cv2.DIST_L2, 5)
        widest = ndi.maximum(dt, lab, np.arange(1, n + 1)) * 2
        junk = np.isin(lab, 1 + np.nonzero(widest <= WIDE)[0])
    return M & ~junk, junk


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        rows = []
        for key in sorted({d.ref_key(r) for _, r in d.pairs()}):
            M, junk = clean(key)[0], clean(key)[1]
            rows.append(
                dict(
                    sheet=key,
                    cutout_px=int(M.sum() + junk.sum()),
                    junk_px=int(junk.sum()),
                    share=round(junk.sum() / max(1, M.sum() + junk.sum()), 3),
                )
            )
            print(rows[-1])
        assert len(rows) == 27, len(rows)
        with open(os.path.join(HERE, "out", "dejunk.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    else:
        raise SystemExit(__doc__)
