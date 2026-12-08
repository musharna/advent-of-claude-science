# Post clip (about 22 s, 1440x1080, 30 fps): SAM 3 asked for what four mimics imitate (outline traced, or nothing
# found), then 24 random spider photos where the "ant" hits light up, then all four models' rates per mimic as bars.
# Input: panel/anim/*.npz (panel/anim_masks.py), panel/examples.csv, panel/results/rates.csv. Output: video/mimics.mp4.
# Usage: python anim_mimics.py   (assetgen env: cv2, PIL; ffmpeg on PATH)
import csv
import os
import subprocess
from types import SimpleNamespace as NS

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S, W, H, FPS = 2, 1440, 1080, 30
F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s * S)
INK, MUTED, BG, ORANGE, GRID, PALE, REL = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (225, 223, 216),
    (184, 182, 174),
    (96, 96, 92),
)
HERO = [  # mimic, name, word, what it really is; the first is the hook, so it stays longest
    ("ant_spider", "Ant-mimic spider", "ant", "It's a jumping spider.", 3.0),
    ("clearwing", "Clearwing moth", "wasp", "It's a moth.", 2.2),
    (
        "coral_mimic",
        "Mountain kingsnake",
        "coral snake",
        "It's a harmless kingsnake.",
        2.2,
    ),
    ("owl_butterfly", "Owl butterfly", "owl", "Not every disguise works.", 2.6),
]
ROWS = [
    ("ant_spider", "Ant-mimic spider", "an ant"),
    ("clearwing", "Clearwing moth", "a wasp"),
    ("coral_mimic", "Coral snake mimics", "a coral snake"),
    ("orchid_mantis", "Orchid mantis", "a flower"),
    ("dracula", "Dracula orchid", "a mushroom"),
    ("owl_butterfly", "Owl butterfly", "an owl"),
]
MODELS = [
    ("sam3", "SAM 3"),
    ("qwen", "Qwen2.5-VL"),
    ("bioclip2", "BioCLIP 2"),
    ("clip_l14", "CLIP"),
]
R = {
    (r["mimic"], r["model"]): NS(
        mimic_rate=float(r["mimic_rate"]),
        relative=float(r["relative"]),
        verdict=r["verdict"],
    )
    for r in csv.DictReader(open("panel/results/rates.csv"))
}
EX = {(r["mimic"], r["role"]): r for r in csv.DictReader(open("panel/examples.csv"))}
P = list(csv.DictReader(open("panel/photos.csv")))
pct = lambda v: f"{int(100 * v + 0.5)}%"  # half up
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


def contours(mask, size):
    """Outer contours of the mask (one per instance), as points scaled to a size x size tile."""
    cs, _ = cv2.findContours(
        mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    cs = [c[:, 0, :].astype(float) * size / mask.shape[0] for c in cs if len(c) > 20]
    return [c[:: max(1, len(c) // 600)] for c in cs]


def tile(img, mask, size, tint, dim=0.0):
    a = cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA).astype(float)
    m = cv2.resize(
        mask.astype(np.uint8), (size, size), interpolation=cv2.INTER_NEAREST
    ).astype(bool)
    a[m] = (1 - 0.22 * tint) * a[m] + 0.22 * tint * np.array(ORANGE)
    a = (1 - dim) * a + dim * np.array(BG)
    return Image.fromarray(a.astype(np.uint8))


def trace(dr, cs, x, y, frac, width):
    for pts in cs:
        k = int(len(pts) * frac)
        if k > 1:
            p = [(x + px, y + py) for px, py in pts[:k]]
            if frac >= 1:
                p.append((x + pts[0][0], y + pts[0][1]))
            dr.line(p, fill=ORANGE, width=width, joint="curve")


hero = []
for key, name, word, real, hold in HERO:
    z = np.load(f"panel/anim/hero_{key}.npz")
    img, m = square(z["img"], z["mask"], center_on_mask=False)
    cr = (
        EX[key, "mimic"]["credit"]
        .replace("(c) ", "")
        .replace(", some rights reserved (CC BY)", "")
    )
    lic = "CC0" if EX[key, "mimic"]["license"] == "cc0" else "CC BY"
    hero.append(
        (
            name,
            word,
            real,
            hold,
            img,
            m,
            contours(m, 760 * S),
            int(z["hit"]),
            float(z["score"]),
            cr,
            lic,
        )
    )
grid = []
for i in range(24):
    z = np.load(f"panel/anim/grid_{i:02d}.npz")
    img, m = square(z["img"], z["mask"], center_on_mask=False)
    grid.append((int(z["hit"]), img, m))
n_sp = {
    g: sum(r["mimic"] == "ant_spider" and r["role"] == g for r in P)
    for g in ("mimic", "relative")
}
STARTS = np.cumsum([0] + [h[3] for h in hero])
T_GRID = STARTS[-1]
T_BARS = T_GRID + 6.5
T_END = T_BARS + 7.5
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
    ]
    + [
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        "video/mimics.mp4",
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
            "Ask an AI model to find",
            font=F("SemiBold", 54),
            fill=INK,
        )
        dr.text(
            (60 * S, 105 * S),
            "what each mimic imitates",
            font=F("SemiBold", 54),
            fill=INK,
        )
        k = int(np.searchsorted(STARTS, t, side="right") - 1)
        u = t - STARTS[k]
        name, word, real, _, img, m, cs, hit, sc, cr, lic = hero[k]
        tl = tile(img, m, 760 * S, ease((u - 1.0) / 0.4))
        if k > 0 and u < 0.3:
            prev = hero[k - 1]
            tl = Image.blend(tile(prev[4], prev[5], 760 * S, 1.0), tl, ease(u / 0.3))
        im.paste(tl, (60 * S, 220 * S))
        dd = ImageDraw.Draw(im)
        trace(dd, cs, 60 * S, 220 * S, ease((u - 0.35) / 0.7), 7 * S)
        dd.text((880 * S, 280 * S), name, font=F("SemiBold", 48), fill=INK)
        dd.text(
            (880 * S, 350 * S), f"Find: “{word}”", font=F("Regular", 36), fill=MUTED
        )
        a = ease((u - 0.9) / 0.3)
        if a > 0:
            label = f"{word}  {sc:.2f}" if hit else f"no {word} found"
            bw = dd.textlength(label, font=F("SemiBold", 46)) / S + 50
            dd.rounded_rectangle(
                [880 * S, 450 * S, (880 + bw) * S, 550 * S],
                radius=18 * S,
                fill=fade(ORANGE if hit else PALE, a),
            )
            dd.text(
                (905 * S, 500 * S), label, font=F("SemiBold", 46), fill=BG, anchor="lm"
            )
            dd.text(
                (880 * S, 565 * S),
                "SAM 3 (Meta), confidence" if hit else "SAM 3 (Meta)",
                font=F("Regular", 28),
                fill=fade(MUTED, a),
            )
            dd.text((880 * S, 650 * S), real, font=F("SemiBold", 42), fill=fade(INK, a))
        dd.text(
            (880 * S, 955 * S),
            f"Photo: {cr}, iNaturalist, {lic}",
            font=F("Regular", 22),
            fill=MUTED,
        )
    elif t < T_BARS:
        u = t - T_GRID
        dr.text(
            (50 * S, 40 * S),
            "24 random photos: outlined = “ant” found",
            font=F("SemiBold", 50),
            fill=INK,
        )
        ts = 150
        dim = 0.6 * ease(
            (u - 2.3) / 0.5
        )  # non-hits recede once every outline has drawn
        for i, (hit, img, m) in enumerate(grid):
            j = i % 12
            x = (50 if i < 12 else 760) + (j % 4) * (ts + 8)
            y = 160 + (j // 4) * (ts + 8)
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
                trace(d2, contours(m, ts * S), x * S, y * S, on, 4 * S)
                if on > 0:
                    b = 3 * S
                    d2.rectangle(
                        [x * S - b, y * S - b, (x + ts) * S + b, (y + ts) * S + b],
                        outline=fade(ORANGE, on),
                        width=6 * S,
                    )
        dd = ImageDraw.Draw(im)
        dd.text(
            (50 * S, 660 * S),
            "12 ant-mimic spiders",
            font=F("SemiBold", 40),
            fill=ORANGE,
        )
        dd.text(
            (760 * S, 660 * S),
            "12 other jumping spiders",
            font=F("SemiBold", 40),
            fill=INK,
        )
        a = ease((u - 2.4) / 0.4)
        if a > 0:
            n1, n2 = sum(g[0] for g in grid[:12]), sum(g[0] for g in grid[12:])
            dd.text(
                (50 * S, 715 * S),
                f"{n1} outlined",
                font=F("Regular", 36),
                fill=fade(ORANGE, a),
            )
            dd.text(
                (760 * S, 715 * S),
                f"{n2} outlined",
                font=F("Regular", 36),
                fill=fade(INK, a),
            )
        a = ease((u - 3.4) / 0.5)
        if a > 0:
            r = R[("ant_spider", "sam3")]
            dd.text(
                (50 * S, 880 * S),
                f"All {n_sp['mimic'] + n_sp['relative']} photos:",
                font=F("Regular", 36),
                fill=fade(MUTED, a),
            )
            dd.text(
                (50 * S, 930 * S),
                f"{pct(r.mimic_rate)} of ant-mimic spiders vs {pct(r.relative)} of other jumping spiders",
                font=F("SemiBold", 44),
                fill=fade(INK, a),
            )
    else:
        u = t - T_BARS
        a0 = ease(u / 0.4)
        dr.text(
            (50 * S, 40 * S),
            "Four models, six mimics",
            font=F("SemiBold", 54),
            fill=fade(INK, a0),
        )
        dr.text(
            (50 * S, 115 * S),
            "Share of mimic photos called the thing it imitates",
            font=F("Regular", 34),
            fill=fade(MUTED, a0),
        )
        cx = [690 + 205 * j for j in range(4)]
        top, step = 265, 120
        for x, (_, mn) in zip(cx, MODELS):
            dr.text(
                (x * S, (top - 55) * S),
                mn,
                font=F("SemiBold", 30),
                fill=fade(INK, a0),
                anchor="mm",
            )
        for i, (key, name, word) in enumerate(ROWS):
            y = top + i * step
            a = ease((u - 0.5 - 0.45 * i) / 0.3)
            if a <= 0:
                continue
            g = ease((u - 0.6 - 0.45 * i) / 0.9)
            if i:
                dr.line(
                    [50 * S, (y - 16) * S, (W - 50) * S, (y - 16) * S],
                    fill=fade(GRID, a),
                    width=2 * S,
                )
            dr.text(
                (50 * S, (y + 30) * S),
                name,
                font=F("SemiBold", 36),
                fill=fade(INK, a),
                anchor="lm",
            )
            dr.text(
                (50 * S, (y + 74) * S),
                "looks like " + word,
                font=F("Regular", 28),
                fill=fade(MUTED, a),
                anchor="lm",
            )
            for x, (m, _) in zip(cx, MODELS):
                r = R[(key, m)]
                col = ORANGE if r.verdict == "PASS" else PALE
                bx, bw = x - 85, 170
                dr.text(
                    (x * S, (y + 22) * S),
                    pct(r.mimic_rate * g),
                    font=F("SemiBold", 40),
                    fill=fade(ORANGE if r.verdict == "PASS" else MUTED, a),
                    anchor="mm",
                )
                dr.rounded_rectangle(
                    [bx * S, (y + 52) * S, (bx + bw) * S, (y + 70) * S],
                    4 * S,
                    fill=fade(GRID, a),
                )
                if r.mimic_rate * g > 0:
                    dr.rounded_rectangle(
                        [
                            bx * S,
                            (y + 52) * S,
                            (bx + max(bw * r.mimic_rate * g, 6)) * S,
                            (y + 70) * S,
                        ],
                        4 * S,
                        fill=fade(col, a),
                    )
                if r.relative > 0:
                    dr.rectangle(
                        [
                            bx * S,
                            (y + 77) * S,
                            (bx + max(bw * r.relative * g, 3)) * S,
                            (y + 84) * S,
                        ],
                        fill=fade(REL, a),
                    )
        a = ease((u - 3.6) / 0.5)
        if a > 0:
            dr.rectangle([50 * S, 1000 * S, 110 * S, 1007 * S], fill=fade(REL, a))
            dr.text(
                (125 * S, 1004 * S),
                "close relatives that don't mimic.   Orange: over twice the relatives' rate (95% CI).",
                font=F("Regular", 26),
                fill=fade(MUTED, a),
                anchor="lm",
            )
    ff.stdin.write(np.asarray(im.resize((W, H), Image.LANCZOS)).tobytes())
ff.stdin.close()
ff.wait()
print("wrote video/mimics.mp4", ff.returncode)
