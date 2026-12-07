# Post 1 clip (14 s, 1440x1080, 30 fps): SAM 3's "insect" outline traced on three bee orchid lips, then a grid of
# random held-out photos (24 bee orchids, 12 other orchids) where the hits light up, then the held-out rates.
# Input: fig_masks/<sp>_0.npz, anim/grid_*.npz, heldout.csv, heldout_sam.csv. Output: video/sam_insect.mp4.
# Usage: python anim_sam.py   (assetgen env: cv2, PIL; ffmpeg on PATH)
import csv
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S, W, H, FPS = 2, 1440, 1080, 30
FONT = "fonts/Inter-{}.ttf"
F = lambda w, s: ImageFont.truetype(FONT.format(w), s * S)
INK, MUTED, BG, ORANGE = (34, 34, 34), (120, 120, 114), (250, 249, 246), (232, 106, 18)
SP = ["cretica", "insectifera", "umbilicata"]
HOLD = [
    3.0,
    2.0,
    2.0,
]  # seconds per hero photo; the first is the hook, so it stays longest
SC = {r["file"]: float(r["s_insect"]) for r in csv.DictReader(open("heldout_sam.csv"))}
CR = {
    r["file"]: r["credit"]
    .replace("(c) ", "")
    .replace(", some rights reserved (CC BY)", "")
    for r in csv.DictReader(open("heldout.csv"))
}
ease = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else 1 - (1 - t) ** 3
fade = lambda c, a: tuple(int(BG[i] + (c[i] - BG[i]) * a) for i in range(3))


def square(img, mask, pad=0.75, center_on_mask=True):
    """Square crop around the mask (or the image center), and the matching mask."""
    h, w = mask.shape
    if center_on_mask and mask.any():
        ys, xs = np.where(mask)
        cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        half = min(max(np.ptp(ys), np.ptp(xs)) * pad, cy, cx, h - cy, w - cx)
    else:
        cy, cx, half = h / 2, w / 2, min(h, w) / 2
    y0, x0, n = int(cy - half), int(cx - half), int(2 * half)
    return img[y0 : y0 + n, x0 : x0 + n], mask[y0 : y0 + n, x0 : x0 + n]


def contour(mask, size):
    """Largest outer contour of the mask, as points scaled to a size x size tile."""
    cs, _ = cv2.findContours(
        mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    if not cs:
        return np.zeros((0, 2))
    c = max(cs, key=len)[:, 0, :].astype(float) * size / mask.shape[0]
    return c[:: max(1, len(c) // 600)]


def tile(img, mask, size, tint, dim=0.0):
    a = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA).astype(float)
    m = cv2.resize(
        mask.astype(np.uint8), (size, size), interpolation=cv2.INTER_NEAREST
    ).astype(bool)
    a[m] = (1 - 0.22 * tint) * a[m] + 0.22 * tint * np.array(ORANGE)
    a = (1 - dim) * a + dim * np.array(BG)
    return Image.fromarray(a.astype(np.uint8))


def trace(dr, pts, x, y, frac, width):
    k = int(len(pts) * frac)
    if k > 1:
        p = [(x + px, y + py) for px, py in pts[:k]]
        if frac >= 1:
            p.append((x + pts[0][0], y + pts[0][1]))
        dr.line(p, fill=ORANGE, width=width, joint="curve")


hero = []
for sp in SP:
    z = np.load(f"fig_masks/{sp}_0.npz")
    img, m = square(z["img"], z["mask"])
    hero.append((sp, img, m, contour(m, 760 * S), SC[str(z["src"])], CR[str(z["src"])]))
grid = []
for i in range(36):
    z = np.load(f"anim/grid_{i:02d}.npz")
    img, m = square(z["img"], z["mask"], center_on_mask=False)
    grid.append((str(z["group"]), int(z["hit"]), img, m))
STARTS = np.cumsum([0] + HOLD)
T_GRID, T_END = STARTS[-1], STARTS[-1] + 7.0
os.makedirs("video", exist_ok=True)
ff = subprocess.Popen(
    [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        "video/sam_insect.mp4",
    ],
    stdin=subprocess.PIPE,
)
for f in range(int(T_END * FPS)):
    t = f / FPS
    im = Image.new("RGB", (W * S, H * S), BG)
    dr = ImageDraw.Draw(im)
    if t < T_GRID:
        dr.text(
            (60 * S, 40 * S),
            "Asked to find an “insect”,",
            font=F("SemiBold", 54),
            fill=INK,
        )
        dr.text(
            (60 * S, 105 * S),
            "an AI model outlines the bee orchid",
            font=F("SemiBold", 54),
            fill=INK,
        )
        k = int(np.searchsorted(STARTS, t, side="right") - 1)
        u = t - STARTS[k]
        sp, img, m, pts, sc, cr = hero[k]
        tl = tile(img, m, 760 * S, ease((u - 1.0) / 0.4))
        if k > 0 and u < 0.3:
            prev = hero[k - 1]
            tl = Image.blend(tile(prev[1], prev[2], 760 * S, 1.0), tl, ease(u / 0.3))
        im.paste(tl, (60 * S, 220 * S))
        dd = ImageDraw.Draw(im)
        trace(dd, pts, 60 * S, 220 * S, ease((u - 0.35) / 0.7), 7 * S)
        dd.text((880 * S, 360 * S), f"Ophrys {sp}", font=F("SemiBold", 48), fill=INK)
        a = ease((u - 0.9) / 0.3)
        if a > 0:
            dd.rounded_rectangle(
                [880 * S, 450 * S, 1290 * S, 550 * S],
                radius=18 * S,
                fill=fade(ORANGE, a),
            )
            dd.text(
                (905 * S, 500 * S),
                f"insect  {sc:.2f}",
                font=F("SemiBold", 50),
                fill=BG,
                anchor="lm",
            )
            dd.text(
                (880 * S, 565 * S),
                "SAM 3 (Meta), confidence",
                font=F("Regular", 28),
                fill=fade(MUTED, a),
            )
            dd.text(
                (880 * S, 650 * S),
                "No insect in the photo.",
                font=F("SemiBold", 42),
                fill=fade(INK, a),
            )
        dd.text(
            (880 * S, 955 * S),
            f"Photo: {cr}, iNaturalist, CC BY",
            font=F("Regular", 22),
            fill=MUTED,
        )
    else:
        u = t - T_GRID
        dr.text(
            (50 * S, 40 * S),
            "36 random photos: outlined = “insect” found",
            font=F("SemiBold", 50),
            fill=INK,
        )
        ts = 135
        dim = 0.6 * ease(
            (u - 2.3) / 0.5
        )  # non-hits recede once every outline has drawn
        for i, (grp, hit, img, m) in enumerate(grid):
            j = i if i < 24 else i - 24
            x = 50 + (j % 6) * (ts + 8) if i < 24 else 960 + (j % 3) * (ts + 8)
            y = 160 + (j // 6) * (ts + 8) if i < 24 else 160 + (j // 3) * (ts + 8)
            a = ease((u - 0.02 * i) / 0.3)
            if a <= 0:
                continue
            on = ease((u - 1.0 - 0.04 * i) / 0.6) if hit else 0.0
            tl = tile(img, m, ts * S, on, 0.0 if hit else dim)
            if a < 1:
                tl = Image.blend(Image.new("RGB", tl.size, BG), tl, a)
            im.paste(tl, (x * S, y * S))
            if hit:
                d2 = ImageDraw.Draw(im)
                trace(d2, contour(m, ts * S), x * S, y * S, on, 4 * S)
                if on > 0:
                    b = 3 * S
                    d2.rectangle(
                        [x * S - b, y * S - b, (x + ts) * S + b, (y + ts) * S + b],
                        outline=fade(ORANGE, on),
                        width=6 * S,
                    )
        dd = ImageDraw.Draw(im)
        dd.text(
            (50 * S, 750 * S), "24 bee orchids", font=F("SemiBold", 40), fill=ORANGE
        )
        dd.text(
            (960 * S, 750 * S), "12 other orchids", font=F("SemiBold", 40), fill=INK
        )
        a = ease((u - 2.4) / 0.4)
        if a > 0:
            n1, n2 = sum(g[1] for g in grid[:24]), sum(g[1] for g in grid[24:])
            dd.text(
                (50 * S, 805 * S),
                f"{n1} outlined",
                font=F("Regular", 36),
                fill=fade(ORANGE, a),
            )
            dd.text(
                (960 * S, 805 * S),
                f"{n2} outlined",
                font=F("Regular", 36),
                fill=fade(INK, a),
            )
        a = ease((u - 3.4) / 0.5)
        if a > 0:
            dd.text(
                (50 * S, 905 * S),
                "All 938 new photos:",
                font=F("Regular", 36),
                fill=fade(MUTED, a),
            )
            dd.text(
                (50 * S, 955 * S),
                "49% of bee orchids vs 12% of other orchids",
                font=F("SemiBold", 48),
                fill=fade(INK, a),
            )
    ff.stdin.write(np.asarray(im.resize((W, H), Image.LANCZOS)).tobytes())
ff.stdin.close()
ff.wait()
print("wrote video/sam_insect.mp4", ff.returncode)
