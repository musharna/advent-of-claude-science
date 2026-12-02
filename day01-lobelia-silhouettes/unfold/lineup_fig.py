"""All hand silhouettes at one scale, packed in three rows by height; below them in the pair figure,
the code's version of each in the same place (plants the code was not run on drawn pale).
Inputs: the hand silhouettes, out/lineup/<NAME>.npz from run_all.py, Lato-Medium.ttf.
Outputs: out/lineup.png (1600x900, hand only), out/lineup_pair.png (1600x1870, hand above, code below).
Usage: python lineup_fig.py"""

import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cutout"))
import cutout_score as d

BG, INK, BLUE, HAND, PALE = (
    (251, 250, 247),
    (45, 45, 45),
    (38, 108, 222),
    (63, 111, 181),
    (186, 182, 172),
)
W, H, BASE, GAP, SIDE, TOP, VGAP = 1600, 900, 860, 16, 40, 36, 34
LATO = "/usr/share/fonts/truetype/lato/Lato-Medium.ttf"


def load():
    items = []
    for path, _ in d.pairs():
        S, hcm, _ = d.load_sil(path)
        ys, xs = np.nonzero(S)
        items.append(
            dict(
                hcm=float(hcm),
                name=os.path.basename(path)[8:-4],
                m=S[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1],
            )
        )
    items.sort(key=lambda t: t["hcm"])
    for t in items:
        t["wcm"] = (
            t["m"].shape[1] * t["hcm"] / t["m"].shape[0]
        )  # width in cm, from the height in cm
    return items


def pack(items, k, cuts):
    """Three rows of neighbors in height order (tallest row lowest). Each row stands on one line, as low as the
    rows under it allow. Returns [(index, x, baseline)] or None if it does not fit."""
    n = len(items)
    sky = np.zeros(W)  # height already taken above the ground line, per column
    sky[: SIDE + 130] = 20 * k + 50  # room for the scale bar, bottom left
    out = []
    for g in (range(cuts[1], n), range(cuts[0], cuts[1]), range(cuts[0])):
        best = None
        for order in (list(g), list(g)[::-1]):
            ws = [int(round(items[i]["wcm"] * k)) for i in order]
            tot = sum(ws) + GAP * (len(ws) - 1)
            for x in range(SIDE, W - SIDE - tot + 1, 12):
                floor = sky[max(0, x - GAP) : x + tot + GAP].max()
                if best is None or floor < best[0]:
                    best = (floor, x, order, ws)
        if best is None:
            return None
        floor, x, order, ws = best
        lift = floor + (VGAP if floor > 0 else 0)
        if BASE - lift - max(items[i]["hcm"] for i in order) * k < TOP:
            return None
        for i, w in zip(order, ws):
            out.append((i, x, BASE - lift))
            sky[max(0, x - GAP) : x + w + GAP] = lift + items[i]["hcm"] * k
            x += w + GAP
    return out


def layout(items):
    n, best = len(items), None
    for c0 in range(6, n - 8):
        for c1 in range(c0 + 4, n - 3):
            lo, hi = 3.0, (best[0] if best else 3.0) + 3.0
            if pack(items, best[0] + 0.05 if best else lo, (c0, c1)) is None:
                continue
            while hi - lo > 0.04:  # largest scale at which this split fits
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if pack(items, mid, (c0, c1)) else (lo, mid)
            if pack(items, lo, (c0, c1)) and (best is None or lo > best[0]):
                best = (lo, (c0, c1))
    return best[0], pack(items, *best)


def stamp(canvas, mask, zoom, x0, bottom, color):
    """Blend a mask, resized by zoom, with its left edge at x0 and its lowest row at bottom; clipped to the canvas."""
    size = (
        max(1, int(round(mask.shape[1] * zoom))),
        max(1, int(round(mask.shape[0] * zoom))),
    )
    a = (
        cv2.resize(mask.astype(np.float32), size, interpolation=cv2.INTER_AREA) ** 0.5
    )  # keeps hair-thin stems visible
    x0, y0 = int(round(x0)), int(round(bottom)) - size[1]
    cx0, cy0, cx1, cy1 = (
        max(0, x0),
        max(0, y0),
        min(canvas.shape[1], x0 + size[0]),
        min(canvas.shape[0], y0 + size[1]),
    )
    if cx1 <= cx0 or cy1 <= cy0:
        return
    a = a[cy0 - y0 : cy1 - y0, cx0 - x0 : cx1 - x0, None]
    canvas[cy0:cy1, cx0:cx1] = (
        canvas[cy0:cy1, cx0:cx1] * (1 - a) + np.array(color, np.float32) * a
    )


def scale_bar(dr, k, y_off=0):
    bar = int(round(20 * k))
    dr.line(
        (SIDE + 8, y_off + BASE - bar, SIDE + 8, y_off + BASE),
        fill=(110, 110, 110),
        width=5,
    )
    dr.text(
        (SIDE + 22, y_off + BASE - bar / 2 - 24),
        "20 cm",
        fill=(80, 80, 80),
        font=ImageFont.truetype(LATO, 40),
    )


def main():
    items = load()
    k, spots = layout(items)
    print(
        len(items),
        "silhouettes,",
        round(items[0]["hcm"], 1),
        "to",
        round(items[-1]["hcm"], 1),
        "cm; scale",
        round(float(k), 2),
        "px per cm",
    )
    # the hand silhouettes alone
    one = np.full((H, W, 3), BG, np.float32)
    for i, x, b in spots:
        t = items[i]
        stamp(
            one,
            t["m"],
            t["hcm"] * k / t["m"].shape[0],
            x,
            b,
            BLUE if t["name"] == "Siphilitica1" else INK,
        )
    im = Image.fromarray(one.astype(np.uint8))
    scale_bar(ImageDraw.Draw(im), k)
    im.save(os.path.join(HERE, "out", "lineup.png"))
    # hand above, code below
    P2 = H + 70  # where the lower panel starts
    two = np.full((P2 + H, W, 3), BG, np.float32)
    counts = {}
    for i, x, b in spots:
        t = items[i]
        zoom = t["hcm"] * k / t["m"].shape[0]
        stamp(two, t["m"], zoom, x, b, HAND)
        z = np.load(os.path.join(HERE, "out", "lineup", t["name"] + ".npz"))
        status = str(z["status"])
        counts[status] = counts.get(status, 0) + 1
        if status != "done":
            stamp(two, t["m"], zoom, x, P2 + b, PALE)
            continue
        U, Hm = z["U"], z["H"]
        hy, hx = np.nonzero(Hm)
        uy, ux = np.nonzero(U)
        zc = (
            t["hcm"] * k / (hy.max() - hy.min() + 1)
        )  # the code's result is in the hand silhouette's frame
        stamp(
            two,
            U[uy.min() : uy.max() + 1, ux.min() : ux.max() + 1],
            zc,
            x + (ux.min() - hx.min()) * zc,
            P2 + b + (uy.max() - hy.max()) * zc,
            INK,
        )
    im = Image.fromarray(two.astype(np.uint8))
    dr = ImageDraw.Draw(im)
    big, small = ImageFont.truetype(LATO, 56), ImageFont.truetype(LATO, 46)
    dr.text((960, 60), "by hand, 2018", fill=HAND, font=big)
    dr.text((960, P2 + 60), "by code", fill=INK, font=big)
    dr.text((960, P2 + 134), "pale = not attempted", fill=(120, 116, 108), font=small)
    dr.line((SIDE, H + 35, W - SIDE, H + 35), fill=(190, 186, 176), width=5)
    scale_bar(dr, k)
    im.save(os.path.join(HERE, "out", "lineup_pair.png"))
    print("saved both;", counts)


if __name__ == "__main__":
    main()
