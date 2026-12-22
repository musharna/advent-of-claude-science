"""Day 19 video in a dark patch-grid look: what each model gets (patch grid vs color histogram), the 39
species as patch tiles (the image model's lead per species, colors after dropping leaf greens and dark pixels), then the shared model with each species left out as patch bars.
Inputs ../species.csv, ../shared_by_name.csv, one CC BY photo. Output day19.mp4 (1080x1350, 30 fps).
Usage: ~/advent-work/.venv-video/bin/python -I day19.py [t ...]  (times = stills)"""

import csv
import math
import os
import sys

import numpy as np
import skia
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import style as S
from style import SANS, SANS_SB, SERIF_I, C, E, text

W, H = S.W, S.H
MONO = skia.Typeface.MakeFromFile(os.path.join(S.FONTS, "DejaVuSansMono.ttf"))
BG, MINT, CREAM, DIMT = (9, 20, 17), (120, 230, 190), (242, 236, 222), (110, 150, 135)
TAN = (240, 170, 120)
ROSE = (225, 110, 150)
MINT_DIM, TAN_DIM = (62, 84, 76), (84, 76, 68)
PHOTO = f"{S.BULK}/r2/39770148934.jpg"
DATA = os.path.dirname(S.HERE)


def paint(col, a=1.0, stroke=None):
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def photo_px(path, w, h, fx=0.5, fy=0.5):
    im = Image.open(path).convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(round(im.width * fx - w / 2), 0), im.width - w)
    y = min(max(round(im.height * fy - h / 2), 0), im.height - h)
    return im.crop((x, y, x + w, y + h))


def mono(c, s, x, y, size=24, col=DIMT, a=1.0, align="left"):
    return text(c, s, x, y, size, MONO, col, a, align)


def lerp(a, b, u):
    return a + (b - a) * u


def mix(c0, c1, u):
    return tuple(lerp(p, q, u) for p, q in zip(c0, c1))


def hsv_rgb(h, s, v):
    px = np.array([[[int(h), int(s), int(v)]]], np.uint8)
    return tuple(
        int(q) for q in np.asarray(Image.fromarray(px, "HSV").convert("RGB"))[0, 0]
    )


def ground(c, t):
    c.clear(S.C(BG))
    for x in range(0, W, 45):
        c.drawLine(x, 0, x, H, paint(MINT, 0.05, 1))
    for y in range(0, H, 45):
        c.drawLine(0, y, W, y, paint(MINT, 0.05, 1))
    mono(c, "ADVENT OF CLAUDE SCIENCE · DAY 19", 60, 62, 20, MINT, 0.9)


def brackets(c, x, y, w, h, col=MINT, a=0.9, k=22):
    for cx, cy, dx, dy in (
        (x, y, 1, 1),
        (x + w, y, -1, 1),
        (x, y + h, 1, -1),
        (x + w, y + h, -1, -1),
    ):
        c.drawLine(cx, cy, cx + dx * k, cy, paint(col, a, 2.5))
        c.drawLine(cx, cy, cx, cy + dy * k, paint(col, a, 2.5))


# ---------------------------------------------------------------- scene A: what each model gets
PX, PY, PW = 60, 220, 460
IM = photo_px(PHOTO, PW, PW, 0.5, 0.45)
ARR = np.asarray(IM)
PHOTO_SK = S.sk(np.dstack([ARR, np.full((PW, PW), 255, np.uint8)]))
HSV = np.asarray(IM.convert("HSV")).astype(int)
G = PW / 16
# the colors-alone feature (audit/): dark and leaf-green pixels removed, then 18 hues x 4 saturation x 4 brightness levels
def kept(h):
    deg = h[..., 0] * 360 / 256
    return (h[..., 2] >= 46) & ~((deg >= 65) & (deg <= 170) & (h[..., 1] >= 51))


KEEP = kept(HSV)
MASK_SK = S.sk(np.dstack([np.full((PW, PW, 3), BG, np.uint8) * (~KEEP)[..., None], np.where(KEEP, 0, 255).astype(np.uint8)]))
NH = 18
HB, SB, VB = HSV[..., 0] * NH // 256, HSV[..., 1] * 4 // 256, HSV[..., 2] * 4 // 256
def crop224(im):  # the model's input: short side to 224, center crop (purpurata-forms/scripts/embed.py)
    im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    s = 224 / min(im.size)
    im = im.resize((max(224, round(im.width * s)), max(224, round(im.height * s))), Image.Resampling.BICUBIC)
    l, t = (im.width - 224) // 2, (im.height - 224) // 2
    return im.crop((l, t, l + 224, t + 224))


_h = np.asarray(crop224(Image.open(PHOTO).convert("RGB")).convert("HSV")).astype(int)
_k = kept(_h)
JOINT = np.bincount(((_h[..., 0] * NH // 256) * 16 + (_h[..., 1] * 4 // 256) * 4 + _h[..., 2] * 4 // 256)[_k], minlength=NH * 16).reshape(NH, 4, 4) / _k.sum()
PB = JOINT.sum((1, 2))
HX0, HCW, HGAP, HY, HMAX = (
    420,
    25,
    8,
    1190,
    330,
)  # histogram: left x, column width, gap, baseline, tallest bar
BAND_ORDER = [
    (s, v) for s in range(4) for v in range(3, -1, -1)
]  # pale at the bottom, saturated on top
BAND_SEG = {}  # (b, s, v) -> (bottom, top) height above the baseline
for b in range(NH):
    h0 = 0.0
    for s, v in BAND_ORDER:
        h1 = h0 + HMAX * JOINT[b, s, v] / PB.max()
        BAND_SEG[b, s, v] = (h0, h1)
        h0 = h1
BAND_RGB = {
    (b, s, v): hsv_rgb((b + 0.5) / NH * 256, (s + 0.5) * 64, (v + 0.5) * 64)
    for b, s, v in BAND_SEG
}
HUE_RGB = [hsv_rgb((b + 0.5) / NH * 256, 200, 225) for b in range(NH)]


def col_x(b):
    return HX0 + b * (HCW + HGAP)


# what the two big bars hold in this photo; white and gray pixels still fall in a hue bin
TAGS = ((2, "mostly white"), (15, "magenta"))
assert [round(100 * PB[b]) for b, _ in TAGS] == [28, 28] and JOINT[2, 0].sum() > 0.7 * PB[2]
T_MASK, T_TAGS = 5.0, 10.9


# patches the scan bracket visits: the cells with the most flower (pink-purple) pixels, in reading order
_pink = (HSV[..., 0] >= 190) & (HSV[..., 0] <= 250) & (HSV[..., 1] > 60)
_ps = sorted(
    (
        (_pink[j * 29 : (j + 1) * 29, i * 29 : (i + 1) * 29].mean(), j, i)
        for i in range(16)
        for j in range(16)
    ),
    reverse=True,
)
VISIT = [(i, j) for _, j, i in sorted(_ps[:40][::4], key=lambda p: (p[1], p[2]))]

# pixel particles: photo pixel -> a spot in its histogram band
rng = np.random.default_rng(3)
PART = []
for sy in range(7, PW, 15):
    for sx in range(7, PW, 15):
        if not KEEP[sy, sx]:
            continue
        b, s, v = HB[sy, sx], SB[sy, sx], VB[sy, sx]
        h0, h1 = BAND_SEG[b, s, v]
        tx = col_x(b) + rng.uniform(4, HCW - 4)
        ty = HY - (rng.uniform(h0, h1) if h1 > h0 + 1 else h1)
        x0, y0 = PX + sx, PY + sy
        ctrl = (x0 + rng.uniform(-40, 40), ty + rng.uniform(-60, 20))
        t0 = 5.9 + 1.7 * sy / PW + rng.uniform(0, 0.3)
        PART.append((x0, y0, tx, ty, ctrl, t0, tuple(int(q) for q in ARR[sy, sx])))
T_PETALS, T_A_OUT = 8.8, 15.9


def color_hist(c, a, grow, t):
    sa = a * E(t, 5.7, 6.2)
    for k in range(1, 5):  # faint guides at quarters of the tallest bar
        y = HY - HMAX * k / 4
        c.drawLine(HX0 - 10, y, col_x(NH - 1) + HCW + 10, y, paint(MINT, 0.07 * sa, 1))
    c.drawLine(HX0 - 10, HY, col_x(NH - 1) + HCW + 10, HY, paint(MINT, 0.4 * sa, 1.5))
    for b in range(NH):  # hue strip: the x axis
        c.drawRect(skia.Rect.MakeXYWH(col_x(b), HY + 8, HCW, 10), paint(HUE_RGB[b], 0.9 * sa))
    mono(c, "hue →", HX0 - 14, HY + 20, 24, DIMT, sa, "right")
    if grow <= 0:
        return
    for b in range(NH):
        for s, v in BAND_ORDER:
            h0, h1 = BAND_SEG[b, s, v]
            if h1 - h0 < 0.5:
                continue
            c.drawRect(
                skia.Rect.MakeLTRB(
                    col_x(b), HY - h1 * grow, col_x(b) + HCW, HY - h0 * grow
                ),
                paint(BAND_RGB[b, s, v], 0.95 * a),
            )
        if b in dict(TAGS):
            mono(
                c,
                f"{PB[b]:.0%}",
                col_x(b) + HCW / 2,
                HY - BAND_SEG[b, 3, 0][1] * grow - 10,
                26,
                CREAM,
                a * grow,
                "center",
            )
    for k, (b, tag) in enumerate(TAGS):
        tk = T_TAGS + 0.8 * k
        bump = E(t, tk, tk + 0.2) * (1 - E(t, tk + 0.3, tk + 0.9))
        top = HY - BAND_SEG[b, 3, 0][1]
        c.drawRect(skia.Rect.MakeLTRB(col_x(b), top, col_x(b) + HCW, HY), paint(CREAM, 0.35 * bump * a))
        mono(c, tag, col_x(b) + HCW / 2, top - 46, 24, CREAM, a * E(t, tk, tk + 0.4), "center")


def scene_a(c, t):
    a = 1 - E(t, T_A_OUT, T_A_OUT + 0.4)
    if a <= 0:
        return
    text(c, "Color forms in 39 orchid species", 60, 132, 52, SERIF_I, CREAM, a)
    text(
        c,
        "alba = white · semialba = white, colored lip · coerulea = blue",
        60,
        176,
        26,
        SANS,
        DIMT,
        a,
    )
    c.drawImage(PHOTO_SK, PX, PY, skia.SamplingOptions(), paint(MINT, a))
    mk = E(t, T_MASK, T_MASK + 0.7)
    c.drawImage(MASK_SK, PX, PY, skia.SamplingOptions(), paint(MINT, 0.9 * mk * a))
    brackets(c, PX - 12, PY - 12, PW + 24, PW + 24, a=0.9 * a)
    # image model: patch grid sweeps in, then a bracket hops across flower patches
    k = E(t, 0.4, 1.8)
    for q in range(17):
        if q / 16 <= k:
            c.drawLine(
                PX + q * G,
                PY,
                PX + q * G,
                PY + PW * min(1, k * 1.5),
                paint(BG, 0.6 * a, 1.2),
            )
            c.drawLine(
                PX,
                PY + q * G,
                PX + PW * min(1, k * 1.5),
                PY + q * G,
                paint(BG, 0.6 * a, 1.2),
            )
    hop, t_hop = 0.3, 1.9
    for n, (i, j) in enumerate(VISIT):
        if t >= t_hop + n * hop:
            rect = skia.Rect.MakeXYWH(PX + i * G, PY + j * G, G, G)
            c.drawRect(rect, paint(MINT, 0.25 * a * (1 - mk)))
            c.drawRect(rect, paint(MINT, 0.95 * a * (1 - 0.75 * mk), 3.5))
    if t_hop <= t < t_hop + len(VISIT) * hop + 0.6:
        i, j = VISIT[min(int((t - t_hop) / hop), len(VISIT) - 1)]
        brackets(c, PX + i * G - 7, PY + j * G - 7, G + 14, G + 14, a=a, k=8)
    la = a * E(t, 0.8, 1.3)
    mono(c, "image model", 560, 290, 28, MINT, la)
    for q, s in enumerate(
        (
            "sees the photo as",
            "16 × 16 patches:",
            "shape, pattern,",
            "where each color",
            "sits on the flower",
        )
    ):
        mono(c, s, 560, 338 + 34 * q, 26, CREAM, la)
    # colors alone: pixels fly into the color histogram
    color_hist(c, a, E(t, T_PETALS, T_PETALS + 0.9), t)
    pa = a * (1 - E(t, T_PETALS + 0.5, T_PETALS + 1.3))
    if pa > 0:
        for x0, y0, tx, ty, (qx, qy), t0, col in PART:
            u = E(t, t0, t0 + 1.3)
            if u <= 0:
                continue
            x = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * qx + u * u * tx
            y = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * qy + u * u * ty
            c.drawRect(skia.Rect.MakeXYWH(x - 3.5, y - 3.5, 7, 7), paint(col, pa))
    mono(c, "Rhynchostylis gigantea, typical", PX, PY + PW + 40, 24, DIMT, a * (1 - E(t, 5.6, 5.9) + E(t, 9.2, 9.6)))  # away while pixels fly
    for q, s in enumerate(("colors alone: leaf greens", "and dark pixels go first")):
        mono(c, s, 560, 634 + 34 * q, 26, TAN, a * mk)
    la = a * E(t, 9.1, 9.6)  # after the pixels land, so they never cross this text
    mono(c, "colors alone", 60, 812, 28, TAN, la)
    for q, s in enumerate(
        (
            "counts each color:",
            "hue, paleness,",
            "brightness.",
            "One bar per hue,",
            "height = its share",
            "of what is left.",
        )
    ):
        mono(c, s, 60, 858 + 34 * q, 26, CREAM, la)
    for q, s in enumerate(
        ("Both trained on Flickr posts,", "scored on orchid award photos.")
    ):
        text(c, s, 560, 540 + 38 * q, 28, SANS_SB, CREAM, a * E(t, 10.3, 10.8))
    mono(
        c,
        "Photo: Motohiro Sunouchi, Flickr, CC BY 2.0 (cropped)",
        60,
        1262,
        18,
        DIMT,
        a,
    )


# ---------------------------------------------------------------- scene B: one patch per species
D = list(csv.DictReader(open(os.path.join(DATA, "species.csv"))))
for r in D:
    r["clip"], r["hist"] = float(r["clip"]), float(r["flower"])
    r["lead"] = round(
        100 * (r["clip"] - r["hist"])
    )  # points
R1 = [r for r in D if r["round"] == "1"]
R2 = [r for r in D if r["round"] == "2"]
SP = sorted(D, key=lambda r: r["hist"] - r["clip"])  # biggest image-model lead first
LIGHT = {"alba", "yellow", "semialba"}
NOLIGHT = [r for r in SP if r["round"] == "2" and not LIGHT & set(r["classes"].split("/"))]
WITHLIGHT = [r for r in R2 if r not in NOLIGHT]


def avg(rows, k):
    return round(100 * sum(r[k] for r in rows) / len(rows))


assert len(SP) == 39 and (len(WITHLIGHT), len(NOLIGHT)) == (25, 5)
assert [avg(g, k) for g in (WITHLIGHT, NOLIGHT) for k in ("clip", "hist")] == [90, 78, 51, 53]
assert (avg(R1, "clip"), avg(R1, "hist"), avg(R2, "clip"), avg(R2, "hist")) == (
    89,
    70,
    84,
    74,
)
assert sum(r["lead"] >= 10 for r in SP) == 21 and sum(r["lead"] > 0 for r in SP) == 32
TCOLS, TS, TG, TX0, TY0 = 8, 104, 116, 76, 250
FB = (TX0 + (TCOLS * TG - (TG - TS)) / 2, TY0 + (5 * TG - (TG - TS)) / 2)  # grid center
CUT = max(
    i for i, r in enumerate(SP) if r["lead"] >= 10
)  # last tile at 10 points or more
assert CUT == 20 and SP[CUT + 1]["lead"] < 10
T_B_IN = T_A_OUT
T_SW, T_FIRST, T_STEP = (
    T_B_IN + 0.7,
    1.6,
    0.18,
)  # the first tile is slowed down and explained
T_FILLED = T_SW + T_FIRST + 38 * T_STEP + 0.4
T_EX = T_FILLED + 2.4
T_B_OUT = T_EX + 9.0


def tile_xy(i):
    return TX0 + (i % TCOLS) * TG, TY0 + (i // TCOLS) * TG


def tile_t(i):
    return T_SW if i == 0 else T_SW + T_FIRST + (i - 1) * T_STEP


def scene_b(c, t):
    a = E(t, T_B_IN + 0.35, T_B_IN + 0.7) * (
        1 - E(t, T_B_OUT, T_B_OUT + 0.35)
    )  # text after scene A's has gone
    shrink = 1 - E(
        t, T_B_OUT, T_B_OUT + 0.5
    )  # the tiles fold to the center as scene C starts
    fa = E(t, T_B_IN + 0.1, T_B_IN + 0.45) * shrink
    if a <= 0 and fa <= 0:
        return
    w = text(c, "Image model", 60, 132, 52, SERIF_I, MINT, a)
    w += text(c, " vs ", 60 + w, 132, 52, SERIF_I, CREAM, a)
    text(c, "colors alone", 60 + w, 132, 52, SERIF_I, TAN, a)
    text(
        c,
        "one patch per species: how many points the image model is ahead",
        60,
        176,
        26,
        SANS,
        DIMT,
        a,
    )
    dim_k = E(t, T_EX, T_EX + 0.6)
    c.save()
    c.translate(*FB)
    c.scale(max(shrink, 0.01), max(shrink, 0.01))
    c.translate(-FB[0], -FB[1])
    brackets(c, TX0 - 14, TY0 - 14, TCOLS * TG + 10, 5 * TG + 10, a=0.9 * fa)
    ahead = big = 0
    cur = None
    for i, r in enumerate(SP):
        x, y = tile_xy(i)
        ti = tile_t(i)
        u = E(t, ti, ti + (0.9 if i == 0 else 0.35))
        c.drawRect(skia.Rect.MakeXYWH(x, y, TS, TS), paint(MINT, 0.12 * fa, 1))
        if u <= 0:
            continue
        if t < (tile_t(i + 1) if i < 38 else ti + T_STEP):
            cur = (i, x, y)
        d = r["lead"]
        exc = r in NOLIGHT
        k = fa * (1 - 0.35 * dim_k * (not exc))
        fill = skia.Rect.MakeXYWH(x, y + TS * (1 - u), TS, TS * u)
        shown = round(d * u)
        if d > 0:
            c.drawRect(fill, paint(MINT, (0.12 + 0.7 * min(d / 45, 1)) * k))
            dark = (
                mix(CREAM, BG, E(t, ti + 0.35, ti + 0.6)) if d > 22 else CREAM
            )  # dark on bright tiles once full
            col = mix(dark, CREAM, E(t, T_EX, T_EX + 0.2))
            mono(c, f"+{shown}", x + TS / 2, y + TS / 2 + 10, 30, col, k, "center")
            ahead += u >= 1
            big += u >= 1 and d >= 10
        elif d == 0:
            c.drawRect(skia.Rect.MakeXYWH(x, y, TS, TS), paint(CREAM, 0.5 * k * u, 2))
            mono(c, "0", x + TS / 2, y + TS / 2 + 10, 30, CREAM, k * u, "center")
        else:
            c.drawRect(fill, paint(TAN, 0.25 * k))
            c.drawRect(skia.Rect.MakeXYWH(x, y, TS, TS), paint(TAN, k * u, 2.5))
            mono(c, f"−{-shown}", x + TS / 2, y + TS / 2 + 10, 30, TAN, k, "center")
        if r["round"] == "1":
            c.drawCircle(x + 15, y + 15, 8, paint(CREAM, k))
    # the 10-point line falls after tile CUT
    x, y = tile_xy(CUT)
    c.drawLine(
        x + TS + 6,
        y - 6,
        x + TS + 6,
        y + TS + 6,
        paint(MINT, fa * E(t, tile_t(CUT) + 0.35, tile_t(CUT) + 0.6), 4),
    )
    if cur and t < T_FILLED:
        brackets(c, cur[1] - 8, cur[2] - 8, TS + 16, TS + 16, CREAM, fa, 12)
    ea = a * E(t, T_EX + 0.4, T_EX + 0.9)
    for r in NOLIGHT:  # outline the five species with no light form
        x, y = tile_xy(SP.index(r))
        pulse = 4 + 2 * math.sin((t - T_EX) * 3.0) ** 2
        c.drawRect(skia.Rect.MakeXYWH(x - 3, y - 3, TS + 6, TS + 6), paint(CREAM, ea * shrink, pulse))
    c.restore()
    # a worked example on the first tile, then the legend; a name ticker follows the scan bracket
    r0 = SP[0]
    xa = a * E(t, T_SW + 0.2, T_SW + 0.6) * (1 - E(t, T_SW + 4.6, T_SW + 5.0))
    g, sp = r0["species"].split(" ", 1)
    w = text(c, f"{S.GA[g]} {sp}:  ", 60, 876, 26, SANS_SB, CREAM, xa)
    w += mono(c, f"{round(100 * r0['clip'])}%", 60 + w, 876, 26, MINT, xa)
    w += mono(c, " − ", 60 + w, 876, 26, CREAM, xa)
    w += mono(c, f"{round(100 * r0['hist'])}%", 60 + w, 876, 26, TAN, xa)
    mono(c, f" = +{r0['lead']} points", 60 + w, 876, 26, CREAM, xa)
    la = a * E(t, T_SW + 5.0, T_SW + 5.4)
    c.drawCircle(70, 868, 8, paint(CREAM, la))
    text(c, "the 9 “which named form?” species", 88, 876, 24, SANS, CREAM, la)
    oa = a * E(t, T_FILLED + 0.4, T_FILLED + 0.8)
    c.drawRect(skia.Rect.MakeXYWH(560, 858, 18, 18), paint(TAN, oa, 2.5))
    text(c, "colors alone ahead", 590, 876, 24, SANS, CREAM, oa)
    w = mono(c, "image model ahead: ", 60, 940, 26, CREAM, a)
    mono(c, f"{ahead} / 39", 60 + w, 940, 26, MINT, a)
    w = mono(c, "by 10 points or more: ", 560, 940, 26, CREAM, a)
    mono(c, f"{big}", 560 + w, 940, 26, MINT, a)
    ra0 = a * E(t, T_FILLED, T_FILLED + 0.4)
    mono(c, "average hit rate per form (one answer for all: 45-47%)", 60, 990, 24, DIMT, ra0)
    mono(c, "a color model tuned per species: 68% and 78%", 60, 1100, 24, DIMT, a * E(t, T_FILLED + 0.9, T_FILLED + 1.3))
    for k, (rows, label) in enumerate(
        (
            (R1, "9 species: which named form?"),
            (R2, "30 species: named form or typical?"),
        )
    ):
        y = 1028 + 36 * k
        ra = a * E(t, T_FILLED + 0.3 * k, T_FILLED + 0.4 + 0.3 * k)
        text(c, label, 60, y, 26, SANS, CREAM, ra)
        w = mono(c, f"{avg(rows, 'hist')}%", 1020, y, 26, TAN, ra, "right")
        w += mono(c, " vs ", 1020 - w, y, 22, DIMT, ra, "right")
        mono(c, f"{avg(rows, 'clip')}%", 1020 - w, y, 26, MINT, ra, "right")
    if ea <= 0:
        return
    text(c, "Of the 30, the lead is in species with a light form:", 60, 1156, 28, SANS_SB, CREAM, ea)
    for n, (rows, label) in enumerate(
        (
            (WITHLIGHT, "25 with a white, yellow or semialba form"),
            (NOLIGHT, "5 without one (outlined): no lead on average"),
        )
    ):
        y = 1200 + 40 * n
        ca = a * E(t, T_EX + 1.0 + 0.8 * n, T_EX + 1.5 + 0.8 * n)
        text(c, label, 60, y, 26, SANS, CREAM, ca)
        w = mono(c, f"{avg(rows, 'hist')}%", 1020, y, 26, TAN, ca, "right")
        w += mono(c, " vs ", 1020 - w, y, 22, DIMT, ca, "right")
        mono(c, f"{avg(rows, 'clip')}%", 1020 - w, y, 26, MINT, ca, "right")


# ---------------------------------------------------------------- scene C: never saw the species
SH = list(csv.DictReader(open(os.path.join(DATA, "shared_by_name.csv"))))
for r in SH:
    r["own"], r["shared"], r["taught"], r["n"] = (
        float(r["own"]),
        float(r["shared"]),
        int(r["taught"]),
        int(r["n"]),
    )
SH.sort(key=lambda r: (-r["shared"], -r["own"]))
CARRIED = ["semialba", "alba", "yellow", "coerulea"]
assert [r["name"] for r in SH[:5]] == CARRIED + ["typical"]
assert round(100 * (1 - SH[4]["shared"])) == 48
WORD = {"suave": "suavis"}
T_C_IN = T_B_OUT
T_ROWS = T_C_IN + 5.0
T_FILL = T_ROWS + 0.7
T_END = T_FILL + 3.0 + 1.2
T_STOP = T_END + 2.4 + 6.5
NSQ, SQ, GAP, BX = 25, 14, 3, 562
TOP, RH = 300, 68
for r in SH:
    k = sum(r["name"] in q["classes"].split("/") for q in R2)  # test species with this form
    r["note"] = f"taught by {r['taught']}, tested on {k} species"
    assert S.width(r["note"], 24, SANS) < BX - 70, r["note"]


def tiles(c, t):
    a = 1 - E(t, T_ROWS - 0.3, T_ROWS + 0.05)
    out = E(
        t, T_C_IN + 0.35, T_C_IN + 0.95
    )  # tiles spill out of the score flower's hub
    if a <= 0 or out <= 0:
        return
    x0, y0, s, g = 60, 300, 80, 96
    t1, t2 = T_C_IN + 1.6, T_C_IN + 3.1
    held = 7 if t < t2 else 22
    k = (
        E(t, t1, t1 + 0.45) * (1 - E(t, t1 + 1.0, t1 + 1.3))
        if held == 7
        else E(t, t2, t2 + 0.45)
    )
    for i in range(44):
        x, y = (
            lerp(FB[0] - s / 2, x0 + (i % 8) * g, out),
            lerp(FB[1] - s / 2, y0 + (i // 8) * g, out),
        )
        if i == held:
            x, y = lerp(x, 920, k), lerp(y, 460, k)
            c.drawRect(
                skia.Rect.MakeXYWH(x, y, s, s), paint(mix(MINT, CREAM, k), lerp(0.55, 0.9, k) * a * out**2)
            )
        elif i < 30:
            c.drawRect(skia.Rect.MakeXYWH(x, y, s, s), paint(MINT, 0.55 * a * out**2))
        else:
            c.drawRect(skia.Rect.MakeXYWH(x, y, s, s), paint(MINT, 0.7 * a * out**2, 1.5))
    la = a * E(t, T_C_IN + 0.9, T_C_IN + 1.3)
    yl = y0 + 6 * g + 40
    c.drawRect(skia.Rect.MakeXYWH(60, yl - 18, 18, 18), paint(MINT, 0.55 * la))
    text(c, "30 form-or-typical species (judged)", 88, yl, 26, SANS, CREAM, la)
    c.drawRect(skia.Rect.MakeXYWH(60, yl + 22, 18, 18), paint(MINT, 0.7 * la, 1.5))
    text(c, "14 more, training only", 88, yl + 40, 26, SANS, CREAM, la)
    ta = a * E(t, t1 + 0.3, t1 + 0.7)
    mono(c, "train: the other 43", 60, yl + 96, 26, MINT, ta)
    mono(c, "test", 960, 580, 26, CREAM, a * max(0.0, k - 0.8) / 0.2, "center")


def scene_c(c, t):
    tiles(
        c, t
    )  # before the title, so the tiles grow out of the center from their first frame
    ta = E(t, T_C_IN + 0.4, T_C_IN + 0.8)  # after scene B's title has gone
    if ta <= 0:
        return
    text(c, "One model, species left out", 60, 132, 52, SERIF_I, CREAM, ta)
    text(
        c,
        "each form-or-typical species takes a turn as the test",
        60,
        176,
        26,
        SANS,
        DIMT,
        ta,
    )
    a = E(t, T_ROWS - 0.15, T_ROWS + 0.2)
    if a <= 0:
        return
    c.drawRect(skia.Rect.MakeXYWH(60, 212, 18, 18), paint(MINT, a))
    text(
        c,
        "named right by the model not taught that species' forms",
        88,
        229,
        24,
        SANS,
        CREAM,
        a,
    )
    c.drawRect(skia.Rect.MakeXYWH(67, 244, 4, 24), paint(CREAM, a))
    text(c, "each species' own model", 88, 264, 24, SANS, CREAM, a)
    span = NSQ * (SQ + GAP) - GAP
    for i, r in enumerate(SH):
        y = TOP + 22 + i * RH
        la = a * E(t, T_ROWS - 0.2 + 0.08 * i, T_ROWS + 0.2 + 0.08 * i)
        text(c, WORD.get(r["name"], r["name"]), 60, y, 28, SANS_SB, CREAM, la)
        text(
            c,
            r["note"],
            60,
            y + 30,
            24,
            SANS,
            DIMT,
            la,
        )
        nf = round(NSQ * r["shared"])
        t0 = T_FILL + 0.3 * i
        for k in range(NSQ):
            x = BX + k * (SQ + GAP)
            rect = skia.Rect.MakeXYWH(x, y - 17, SQ, SQ)
            if k < nf and t >= t0 + 0.03 * k:
                glow = (
                    0.35
                    * max(0.0, math.cos(k * 0.3 + i * 0.4 - (t - T_END) * 3.0)) ** 8
                    if t > T_END
                    else 0
                )
                c.drawRect(rect, paint(mix(MINT, CREAM, glow), la))
            elif r["name"] == "typical" and k >= nf and t >= t0 + 0.03 * k + 0.3:
                c.drawRect(rect, paint(ROSE, 0.85 * la))
            else:
                c.drawRect(rect, paint(MINT, 0.35 * la, 1.2))
        ox = BX + r["own"] * span
        c.drawRect(skia.Rect.MakeXYWH(ox - 2, y - 25, 4, 32), paint(CREAM, la))
        pa = la * E(t, t0 + 0.7, t0 + 1.0)
        mono(
            c,
            f"{round(100 * r['shared'])}%",
            1040,
            y,
            24,
            MINT if r["shared"] > 0 else DIMT,
            pa,
            "right",
        )
        if r["name"] == "typical":
            mono(
                c,
                "rest called a form",
                BX + nf * (SQ + GAP),
                y + 30,
                24,
                ROSE,
                la * E(t, t0 + 1.0, t0 + 1.4),
            )
    ba = a * E(t, T_END, T_END + 0.5) * (0.75 + 0.25 * math.sin((t - T_END) * 2.2))
    brackets(c, 40, TOP - 16, 1015, 4 * RH + 12, a=ba)
    yb = TOP + 11 * RH + 40
    lines = (
        ("Named alba, semialba, yellow and coerulea,", T_END + 0.4),
        ("but called 48% of typical photos a form.", T_END + 1.2),
        ("Missed the forms few other species had;", T_END + 2.4),
        ("rubra and flammea it was never taught.", T_END + 2.4),
    )
    for q, (s, t0) in enumerate(lines):
        text(c, s, 60, yb + 38 * q, 28, SANS_SB, CREAM, a * E(t, t0, t0 + 0.5))


def draw(c, t):
    ground(c, t)
    scene_a(c, t)
    scene_b(c, t)
    scene_c(c, t)


if __name__ == "__main__":
    print(
        f"A out {T_A_OUT}, B {T_B_IN}-{T_B_OUT}, where the lead comes from {T_EX}, C rows {T_ROWS}, end {T_END}, stop {T_STOP}"
    )
    S.write(draw, T_STOP, "day19.mp4", [float(x) for x in sys.argv[1:]] or None)
