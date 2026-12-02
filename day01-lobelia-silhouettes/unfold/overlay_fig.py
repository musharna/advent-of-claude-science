"""Picture of one unfolded plant, four panels: cutout colored by part | code's angle | angle-free | hand.
Library only: `figure(M, S, pp, dd, folds, out)` writes the PNG at `out`; imported by unfold.py."""

import cv2
import numpy as np
import render
from PIL import Image

d = render.d
BG = (251, 250, 247)
PART = [(122, 118, 110), (63, 150, 140), (150, 110, 170), (190, 150, 60)]


def upright(mask, theta):
    R = cv2.getRotationMatrix2D((mask.shape[1] / 2, mask.shape[0] / 2), -theta, 1.0)
    c, s = abs(R[0, 0]), abs(R[0, 1])
    W, H = (
        int(mask.shape[1] * c + mask.shape[0] * s) + 2,
        int(mask.shape[1] * s + mask.shape[0] * c) + 2,
    )
    R[0, 2] += W / 2 - mask.shape[1] / 2
    R[1, 2] += H / 2 - mask.shape[0] / 2
    return cv2.warpAffine(mask.astype(np.float32), R, (W, H)) > 0.4


def pic(mask, col, H):
    ys, xs = np.nonzero(mask)
    mm = mask[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    im = np.zeros(mm.shape + (3,), np.uint8)
    im[:] = BG
    im[mm] = col
    return cv2.resize(
        im,
        (max(1, int(im.shape[1] * H / im.shape[0])), H),
        interpolation=cv2.INTER_AREA,
    )


def figure(M, S, pp, dd, folds, out, H=1100):
    sheet = np.zeros(M.shape + (3,), np.uint8)
    sheet[:] = BG
    for k in range(int(pp["seg"].max()) + 1):
        sel = pp["seg"] == k
        sheet[pp["ys"][sel], pp["xs"][sel]] = PART[k % len(PART)]
    for f in folds:
        cv2.circle(sheet, (int(f[0]), int(f[1])), 16, (200, 40, 40), 3)
    y0, y1, x0, x1 = (
        pp["ys"].min() - 25,
        pp["ys"].max() + 25,
        pp["xs"].min() - 25,
        pp["xs"].max() + 25,
    )
    sheet = sheet[max(0, y0) : y1, max(0, x0) : x1]
    sheet = cv2.resize(
        sheet,
        (int(sheet.shape[1] * H / sheet.shape[0]), H),
        interpolation=cv2.INTER_AREA,
    )
    own, matched = render.render(pp), render.render(pp, dd if dd else None)
    r_own, r_m = d.register(S, own), d.register(S, matched)
    tiles = [
        sheet,
        pic(upright(own, r_own["theta"]), (201, 102, 43), H),
        pic(upright(matched, r_m["theta"]), (224, 160, 110), H),
        pic(S, (63, 111, 181), H),
    ]
    gap = np.zeros((H, 70, 3), np.uint8)
    gap[:] = BG
    row = tiles[0]
    for t in tiles[1:]:
        row = np.concatenate([row, gap, t], axis=1)
    row = cv2.copyMakeBorder(row, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=BG)
    Image.fromarray(row).save(out)
