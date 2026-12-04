"""Answer picture: outside-test flowers as people see them, their real UV pattern and the model's
guess, at the photos' full resolution (the 256 px guess enlarged onto its crop).
Inputs: pairs/<id>_{vis,uv,mask}.png, out/pred/A/<id>.npy, out/scores.csv. Output: out/answer.png.
Usage: python answer_fig.py"""

import os

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
# of the 13 outside-test flowers by model score: the median (hidden in the first post), 2nd best,
# worst
ROWS = [
    ("u_touko14a03", "the primrose\nfrom post 1"),
    ("u_touko14a17", "a daisy-like\nflower"),
    ("u_kukka02", "a pansy"),
]
COLS = ["what we see", "real UV", "model's guess"]
CREDIT = [
    "UV and guess: each flower stretched from its darkest to brightest spot; real UV lightly"
    " smoothed.",
    "Photos cropped: Lasse Ylianttila, uv4plants.org, CC BY-SA 4.0. This picture: CC BY-SA 4.0.",
]
CELL, PAD, BG, INK = 400, 18, (251, 250, 247), (27, 27, 27)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def pattern(a, m):
    """UV pattern within the flower, as scored (standardized, shown over +-2.5 sd); background
    black."""
    z = np.clip(((a - a[m].mean()) / (a[m].std() + 1e-6) + 2.5) / 5, 0, 1)
    z[~m] = 0
    return Image.fromarray((z * 255).astype(np.uint8)).convert("RGB")


def view_box(vis, m):
    """Square around the flowers (fragments under 5% of the mask left out), kept inside the photo
    area of the crop (the training crops are padded with black) and above the copyright line; the
    largest flower alone if they don't fit."""
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    vy, vx = np.where(vis.sum(0) > 0)
    for keep in (
        np.isin(lab, 1 + np.flatnonzero(sizes >= 0.05 * m.sum())),
        lab == 1 + np.argmax(sizes),
    ):
        ys, xs = np.where(keep)
        side = max(np.ptp(ys), np.ptp(xs)) * 1.12
        # the masks stop above the copyright line, so the box ends just below the lowest flower
        bottom = min(vy.max() + 1, ys.max() + 3)
        if side <= min(bottom - vy.min(), np.ptp(vx) + 1):
            break
    side = min(side, bottom - vy.min(), np.ptp(vx) + 1)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    y0 = int(np.clip(cy - side / 2, vy.min(), bottom - side))
    x0 = int(np.clip(cx - side / 2, vx.min(), vx.max() + 1 - side))
    return (x0, y0, x0 + int(side), y0 + int(side)), keep


def full_res(pid):
    """Photo, UV, flower mask at full size, and the model's guess placed back on the crop it was
    made from (the same square as train.prepare: mask bounding box x 1.2, centered)."""
    p = os.path.join(HERE, "pairs", pid)
    vis = (
        np.asarray(Image.open(p + "_vis.png").convert("RGB"), np.float32).transpose(
            2, 0, 1
        )
        / 255
    )
    uv = np.asarray(Image.open(p + "_uv.png").convert("RGB"), np.float32).mean(2) / 255
    m = np.asarray(Image.open(p + "_mask.png")) > 127
    cut = int(0.92 * m.shape[0])  # copyright line
    m[cut:] = False
    ys, xs = np.where(m)
    side = int(max(ys.max() + 1 - ys.min(), xs.max() + 1 - xs.min()) * 1.2)
    cy, cx = (ys.min() + ys.max() + 1) // 2, (xs.min() + xs.max() + 1) // 2
    g = np.load(os.path.join(HERE, "out", "pred", "A", pid + ".npy")).astype(np.float32)
    g = np.asarray(Image.fromarray(g, mode="F").resize((side, side), Image.BICUBIC))
    guess = np.zeros(m.shape, np.float32)
    y0, x0 = cy - side // 2, cx - side // 2
    ya, xa = max(y0, 0), max(x0, 0)
    yb, xb = min(y0 + side, m.shape[0]), min(x0 + side, m.shape[1])
    guess[ya:yb, xa:xb] = g[ya - y0 : yb - y0, xa - x0 : xb - x0]
    shown = vis.copy()
    shown[:, cut:] = 0  # keeps the view box above the copyright line
    return vis, shown, uv, m, guess


def main():
    sc = (
        pd.read_csv(os.path.join(HERE, "out", "scores.csv"))
        .query("run == 'A'")
        .set_index("id")
    )
    f, fs = ImageFont.truetype(FONT, 30), ImageFont.truetype(FONT, 22)
    lw = 230
    W = lw + 3 * CELL + 4 * PAD
    H = 60 + len(ROWS) * (CELL + PAD) + 80
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    for j, c in enumerate(COLS):
        d.text(
            (lw + PAD + j * (CELL + PAD) + CELL / 2, 30),
            c,
            font=f,
            fill=INK,
            anchor="mm",
        )
    for i, (pid, label) in enumerate(ROWS):
        vis, shown, uv, m, guess = full_res(pid)
        box, keep = view_box(shown, m)
        # stretch over the whole scored mask, show only the flowers in view
        tiles = [
            Image.fromarray((vis.transpose(1, 2, 0) * 255).astype(np.uint8)),
            # display only: a 7 px median (full-size pixels) takes out JPEG blocks and specks
            masked(pattern(ndimage.median_filter(uv, size=7), m), keep),
            masked(pattern(guess, m), keep),
        ]
        y = 60 + i * (CELL + PAD)
        for j, t in enumerate(tiles):
            out.paste(
                t.crop(box).resize((CELL, CELL), Image.LANCZOS),
                (lw + PAD + j * (CELL + PAD), y),
            )
        d.multiline_text((PAD, y + CELL / 2), label, font=f, fill=INK, anchor="lm")
        print(pid, "r =", sc.loc[pid, "unet"])
    for k, line in enumerate(CREDIT):
        d.text((PAD, H - 58 + 30 * k), line, font=fs, fill=(80, 80, 80), anchor="lm")
    out.save(os.path.join(HERE, "out", "answer.png"))
    print("wrote out/answer.png", out.size)


def masked(im, keep):
    a = np.asarray(im).copy()
    a[~keep] = 0
    return Image.fromarray(a)


if __name__ == "__main__":
    main()
