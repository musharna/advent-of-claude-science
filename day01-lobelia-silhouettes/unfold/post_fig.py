"""Two 1600x900 pictures of L. siphilitica 1, masks only (no sheet photo pixels), one scale: a, the
plant as mounted and the hand silhouette; b, the plant colored by SAM 3 part, unfolded by code, by hand.
Inputs: as zones.py; font /usr/share/fonts/truetype/lato/Lato-Medium.ttf.
Outputs: out/post_day1_a.png, out/post_day1_b.png.
Usage: python post_fig.py"""

import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zone_view

zones, unfold = zone_view.zones, zone_view.unfold
d, RES = unfold.d, unfold.RES
BG = (251, 250, 247)
COL = dict(
    stem=(196, 150, 40),
    leaf=(86, 140, 84),
    flower=(120, 86, 160),
    root=(92, 72, 58),
    other=(140, 140, 120),
    tape=(214, 98, 84),
    off=(205, 203, 197),
    hand=(63, 111, 181),
)
NAME, KEY, BASE, TIP = "Siphilitica1", "siphilitica", (690, 835), (578, 235)


def main():
    C = zones.compute(NAME, KEY, BASE, TIP, variant="drop")
    pp, L, U, H = C["pp"], C["L"], C["U"], C["H"]
    G = zone_view.mats(pp, C["shape0"], C["theta"])
    A = L["A"]
    seg = np.full(A.shape, -1, int)
    seg[pp["ys"], pp["xs"]] = pp["seg"]
    plant = seg >= 0
    grow = lambda mk, r: cv2.dilate(mk.astype(np.uint8), d._disk(r)) > 0
    lab = np.full(A.shape + (3,), BG, np.uint8)
    lab[plant] = COL["other"]
    lab[plant & grow(unfold.union(L, "flower"), 2) & (seg == len(G) - 1)] = COL[
        "flower"
    ]
    lab[plant & grow(unfold.union(L, "flower"), 2) & (seg == 0)] = COL[
        "root"
    ]  # the model calls the root ball a flower
    lab[plant & grow(unfold.union(L, "leaf"), 2)] = COL["leaf"]
    lab[plant & grow(unfold.union(L, "stem"), 1)] = COL["stem"]
    onl = np.zeros(
        A.shape, np.uint8
    )  # the stem line itself, where the model saw only the leaf lying over it
    cv2.polylines(
        onl, [np.round(pp["P"]).astype(np.int32).reshape(-1, 1, 2)], False, 1, 5
    )
    lab[plant & (onl > 0) & ~(grow(unfold.union(L, "flower"), 2) & (seg == 0))] = COL[
        "stem"
    ]  # not through the root ball
    uy, ux = np.nonzero(U | H)
    z = 780.0 / (
        uy.max() - uy.min() + 1
    )  # output pixels per frame pixel, same for all three
    font = ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-Medium.ttf", 40)

    def paste(canvas, img, mask, cx, bottom):
        ys, xs = np.nonzero(mask)
        img, mask = (
            img[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1],
            mask[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1],
        )
        size = (
            max(1, int(round(img.shape[1] * z))),
            max(1, int(round(img.shape[0] * z))),
        )
        im = cv2.resize(img, size, interpolation=cv2.INTER_AREA)
        mk = cv2.resize(mask.astype(np.float32), size, interpolation=cv2.INTER_AREA)[
            ..., None
        ]
        x0, y0 = int(cx - size[0] / 2), int(bottom - size[1])
        region = canvas[y0 : y0 + size[1], x0 : x0 + size[0]].astype(np.float32)
        canvas[y0 : y0 + size[1], x0 : x0 + size[0]] = (
            region * (1 - mk) + im.astype(np.float32) * mk
        ).astype(np.uint8)

    def finish(canvas, labels, arrow, name):
        im = Image.fromarray(canvas)
        dr = ImageDraw.Draw(im)
        for text, cx in labels:
            dr.text(
                (cx - dr.textlength(text, font=font) / 2, 826),
                text,
                fill=(60, 60, 60),
                font=font,
            )
        x0, x1 = arrow  # folded -> unfolded
        dr.line((x0, 470, x1, 470), fill=(138, 138, 138), width=5)
        dr.polygon(((x1, 452), (x1 + 34, 470), (x1, 488)), fill=(138, 138, 138))
        im.save(os.path.join(HERE, "out", name))

    # the same labeled pixels, moved as the code moved them
    Uc = np.full(U.shape + (3,), BG, np.uint8)
    Um = np.zeros(U.shape, bool)
    for k in range(len(G)):
        part = seg == k
        if not part.any():
            continue
        mk = (
            cv2.warpAffine(
                part.astype(np.float32),
                G[k][:2],
                (U.shape[1], U.shape[0]),
                flags=cv2.INTER_LINEAR,
            )
            > 0.5
        )
        px = cv2.warpAffine(
            lab, G[k][:2], (U.shape[1], U.shape[0]), flags=cv2.INTER_NEAREST
        )
        Uc[mk] = px[mk]
        Um |= mk
    Hc = np.full(H.shape + (3,), COL["hand"], np.uint8)
    # A, the question: the plant as mounted (one flat color, nothing of the method) and the hand silhouette
    a = np.full((900, 1600, 3), BG, np.uint8)
    paste(a, np.full(A.shape + (3,), (70, 70, 70), np.uint8), plant, 480, 808)
    paste(a, Hc, H, 1150, 808)
    finish(
        a,
        (("folded to fit the sheet", 480), ("unfolded by hand", 1150)),
        (760, 900),
        "post_day1_a.png",
    )
    # B, the answer: as mounted colored by part, unfolded by the code, the hand silhouette
    b = np.full((900, 1600, 3), BG, np.uint8)
    paste(b, lab, plant, 300, 808)
    paste(b, Uc, Um, 890, 808)
    paste(b, Hc, H, 1310, 808)
    finish(
        b,
        (
            ("folded to fit the sheet", 300),
            ("unfolded by code", 890),
            ("unfolded by hand", 1310),
        ),
        (560, 700),
        "post_day1_b.png",
    )
    print("saved a and b, scale", round(z * RES, 1), "px per cm")


if __name__ == "__main__":
    main()
