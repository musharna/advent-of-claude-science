"""Day 2 explainer (discovery only), 1080x1350, 30 fps, skia frames piped to ffmpeg.
Design seconds: field of pink C. acaule, pan to the one alba (0-9) / same label for both (9-14.6) / field photos fly to
their places in the model's PCA map (14.6-28.6) / arrow + scores (28.6-37.6) / C. macranthos (37.6-46.8) / two species,
rank + pigment (46.8-56.2) / wall of confirmed albas, 118 species (56.2-60.8) / the 118 species lit on the gallery map (60.8-63.4) / credits.
Captions = narration (script_day2_v4.md). Without WARP=warp.json the design is stretched to an estimated speaking time.
Inputs: map.json, data/field_pink.json + data/albas_open.json (fetch_sets.py), ../axis_acaule.json,
../credits_macranthos.json, ../catalog_pairs.json, confirmed_forms.csv (pigment).
Run: ~/advent-work/.venv-video/bin/python explainer_day2d.py [preview secs...]"""

import csv
import json
import math
import os
import random
import re
import signal
import subprocess
import sys

import numpy as np
import skia
from PIL import Image

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(2400)
W, H, FPS, T0, T_END = 1080, 1350, 30, 0.0, 66.0
PREVIEW = [float(a) for a in sys.argv[1:]]
IMG = "/home/mjarnold/orchid-data/images/"
LATO = "/usr/share/fonts/truetype/lato/Lato-"
TF = {
    k: skia.Typeface.MakeFromFile(LATO + k + ".ttf")
    for k in ("Bold", "BoldItalic", "Regular", "Italic")
}
C = lambda h, a=1.0: skia.Color4f(
    int(h[1:3], 16) / 255, int(h[3:5], 16) / 255, int(h[5:7], 16) / 255, a
)
INK, DIM, PINK, ALBA, ACC, GOOD, DARK = (
    "#F3F1EC",
    "#A3A9B1",
    "#E0709B",
    "#F4F4EE",
    "#7DB3FF",
    "#7BD389",
    "#101215",
)
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def seg(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def eio(u):
    return 4 * u**3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def eout(u):
    return 1 - (1 - u) ** 3


def eback(u, s=1.6):
    u -= 1
    return 1 + (s + 1) * u**3 + s * u**2


def lerp(a, b, u):
    return a + (b - a) * u


def E(t, a, b, f=eio):
    return f(seg(t, a, b))


def window(t, a, b, fin=0.35, fout=0.35):
    return min(E(t, a, a + fin, eout), 1 - E(t, b - fout, b))


def push(t, t_in, t_out, d=110):
    i = E(t, t_in, t_in + 0.8, eout) if t_in is not None else 1.0
    o = E(t, t_out, t_out + 0.8) if t_out is not None else 0.0
    return d * (1 - i) - d * o, i * (1 - o)


_cache = {}


def sk_img(path, n):
    k = (path, n)
    if k not in _cache:
        im = Image.open(path).convert("RGB")
        s = min(im.size)
        im = im.crop(
            (
                (im.width - s) // 2,
                (im.height - s) // 2,
                (im.width + s) // 2,
                (im.height + s) // 2,
            )
        ).resize((n, n), Image.LANCZOS)
        _cache[k] = skia.Image.fromarray(
            np.ascontiguousarray(np.asarray(im.convert("RGBA"))),
            colorType=skia.kRGBA_8888_ColorType,
        )
    return _cache[k]


def card(c, img, cx, cy, size, alpha=1.0, radius=22, border=None, bw=5, shadow=True):
    if alpha <= 0.003 or size < 1:
        return
    if cx + size / 2 < 0 or cx - size / 2 > W or cy + size / 2 < 0 or cy - size / 2 > H:
        return
    rad = radius * size / 400 + 3
    rr = skia.RRect.MakeRectXY(
        skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size), rad, rad
    )
    if shadow:
        p = skia.Paint(AntiAlias=True, Color=C("#000000", 0.55 * alpha))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6 + size / 30))
        c.drawRRect(rr.makeOffset(0, 4 + size / 60), p)
    c.save()
    c.clipRRect(rr, skia.ClipOp.kIntersect, True)
    c.drawImageRect(
        img,
        skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size),
        SAMP,
        skia.Paint(Alphaf=alpha),
    )
    c.restore()
    if border:
        c.drawRRect(
            rr,
            skia.Paint(
                AntiAlias=True,
                Style=skia.Paint.kStroke_Style,
                StrokeWidth=bw,
                Color=C(border, alpha),
            ),
        )


def font(style, size):
    return skia.Font(TF[style], size)


def tokens(text):
    out, it, prev = [], False, " "
    for i, part in enumerate(text.split("*")):
        for j, w in enumerate(part.split(" ")):
            if w:
                out.append(
                    (w, it, bool(j == 0 and i > 0 and not prev.endswith(" ") and out))
                )
        prev = part if part else prev
        it = not it
    return out


def layout(text, size, maxw, bold=True):
    reg, ita = ("Bold", "BoldItalic") if bold else ("Regular", "Italic")
    sp = font(reg, size).measureText(" ")
    lines, cur, cw = [], [], 0
    for w, it, glue in tokens(text):
        ww = font(ita if it else reg, size).measureText(w)
        gap = 0 if (not cur or glue) else sp
        if cur and not glue and cw + gap + ww > maxw:
            lines.append((cur, cw))
            cur, cw, gap = [], 0, 0
        cur.append((w, it, cw + gap))
        cw += gap + ww
    lines.append((cur, cw))
    return lines, reg, ita


def text(
    c, s, x, y, size, color=INK, alpha=1.0, bold=True, align="left", maxw=940, lh=1.22
):
    if alpha <= 0.003:
        return
    lines, reg, ita = layout(s, size, maxw, bold)
    for li, (ws, lw) in enumerate(lines):
        x0 = x - (lw / 2 if align == "center" else lw if align == "right" else 0)
        for w, it, off in ws:
            c.drawString(
                w,
                x0 + off,
                y + li * size * lh,
                font(ita if it else reg, size),
                skia.Paint(AntiAlias=True, Color=C(color, alpha)),
            )


def caption(c, t, a, b, s, y=110, size=42, x=70, align="left", maxw=940):
    if t < a - 0.01 or t > b + 0.01:
        return
    lines, reg, ita = layout(s, size, maxw, True)
    out = 1 - E(t, b - 0.3, b)
    k = 0
    for li, (ws, lw) in enumerate(lines):
        x0 = x - lw / 2 if align == "center" else x
        for w, it, off in ws:
            u = E(t, a + 0.035 * k, a + 0.035 * k + 0.35, eout)
            if u > 0:
                c.drawString(
                    w,
                    x0 + off,
                    y + li * size * 1.24 + 14 * (1 - u) - 6 * (1 - out),
                    font(ita if it else reg, size),
                    skia.Paint(AntiAlias=True, Color=C(INK, u * out)),
                )
            k += 1


def pill(c, s, cx, cy, size, fg, bg, alpha, align="center"):
    if alpha <= 0.003:
        return
    ws, lw = layout(s, size, 4000, True)[0][0]
    x0 = cx - lw / 2 if align == "center" else cx
    c.drawRRect(
        skia.RRect.MakeRectXY(
            skia.Rect.MakeXYWH(
                x0 - size * 0.6, cy - size * 0.85, lw + size * 1.2, size * 1.45
            ),
            size * 0.72,
            size * 0.72,
        ),
        skia.Paint(AntiAlias=True, Color=C(bg, alpha)),
    )
    text(c, s, x0, cy + size * 0.35, size, fg, alpha, True, "left", 4000)


def arrow(c, x0, y0, x1, y1, u, color, width=8, head=26, alpha=1.0):
    if u <= 0 or alpha <= 0:
        return
    xe, ye = lerp(x0, x1, u), lerp(y0, y1, u)
    ang = math.atan2(ye - y0, xe - x0)
    c.drawLine(
        x0,
        y0,
        xe - math.cos(ang) * head * 0.6,
        ye - math.sin(ang) * head * 0.6,
        skia.Paint(
            AntiAlias=True,
            Color=C(color, alpha),
            StrokeWidth=width,
            StrokeCap=skia.Paint.kRound_Cap,
        ),
    )
    p = skia.Path()
    p.moveTo(xe, ye)
    p.lineTo(xe - head * math.cos(ang - 0.45), ye - head * math.sin(ang - 0.45))
    p.lineTo(xe - head * math.cos(ang + 0.45), ye - head * math.sin(ang + 0.45))
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=C(color, alpha)))


# ---------- data ----------
SAX0, SAX1, SAXY = 150, 930, 1060
M = json.load(open("map.json"))
R = M["rows"]
RIDX = {r["path"]: i for i, r in enumerate(R)}
A = json.load(open("../axis_acaule.json"))
B = [
    r
    for r in json.load(open("../credits_macranthos.json"))
    if r["source_id"] != "49696486_6"
]  # foliage/dried photo (Jaret 12-04)
P = {p["species"]: p for p in json.load(open("../catalog_pairs.json"))}
PIG = {
    r["binomial"]: r
    for r in csv.DictReader(
        open("/home/mjarnold/collect/alba_2026-11/out/confirmed_forms.csv")
    )
}
FP = json.load(open("data/field_pink.json"))
ALB = json.load(open("data/albas_open.json"))
Aw = [r for r in A if r["kind"] == "white"]
Ao = [r for r in A if r["kind"] == "ordinary"]
HERO_P, HERO_W = Ao[38], Aw[10]  # matched close framing (contact sheets)
# from chk_field.png: hand-held, no flower in view, pale or yellow-tinged
FP_SKIP = {
    138,
    142,
    149,
    162,
    164,
    165,  # fetch_more_pink.py rows (chk_more_pink.png): dried, blurred, pale
    0,
    4,
    15,
    19,
    20,
    21,
    39,
    47,
    53,
    86,
    87,
    98,
    100,
    115,
    116,
    121,
    125,
    130,
    133,
}
FC, FRW, PITCH, FT = 9, 12, 110, 102
HERO_CELL, ALBA_CELL = (4, 2), (6, 10)
nosa = lambda r: "(CC BY-SA)" not in r["attribution"]
pinks = [r for i, r in enumerate(FP) if i not in FP_SKIP and nosa(r)]
random.Random(5).shuffle(pinks)
pinks = pinks[: FC * FRW - 2]
assert len(pinks) == FC * FRW - 2, len(pinks)
field, it = [], iter(pinks)
for row in range(FRW):
    for col in range(FC):
        r = (
            HERO_P
            if (col, row) == HERO_CELL
            else HERO_W
            if (col, row) == ALBA_CELL
            else next(it)
        )
        field.append(((col, row), r))
field.sort(
    key=lambda e: e[1] is HERO_P or e[1] is HERO_W
)  # the two label cards draw on top


def fworld(col, row):
    return 100 + col * PITCH, 55 + row * PITCH


STRIP_SP = []
DTYP = json.load(open("data/disa_typical.json"))
DALB = P["Disa racemosa"]["form"]
WALL = [r for r in ALB if nosa(r)]
assert len(WALL) == 11, len(WALL)

# map geometry: x = -PC1 (albas right), y = PC2
mx = np.array([-r["pc1"] for r in R])
my = np.array([r["pc2"] for r in R])
kind = np.array([r["kind"] == "white" for r in R])
X0m, X1m = np.percentile(mx, [0.3, 99.7])
Y0m, Y1m = np.percentile(my, [0.3, 99.7])
MAP = (130, 490, 950, 1110)


def to_map(px, py):
    return (
        MAP[0] + (px - X0m) / (X1m - X0m) * (MAP[2] - MAP[0]),
        MAP[3] - (py - Y0m) / (Y1m - Y0m) * (MAP[3] - MAP[1]),
    )


dots = np.array([to_map(a, b) for a, b in zip(mx, my)])
sweep_at = 24.2 + 1.4 * (dots[:, 0] - MAP[0]) / (MAP[2] - MAP[0])
cw = to_map(-M["cent_pc"]["white"][0], M["cent_pc"]["white"][1])
co = to_map(-M["cent_pc"]["ord"][0], M["cent_pc"]["ord"][1])


def tpos(r):
    q = M["test"][r["path"]]
    return to_map(-q["pc1"], q["pc2"])


def mpos(r):
    return tpos(r) if r["path"] in M["test"] else tuple(dots[RIDX[r["path"]]])


FIELD_IDX = {RIDX[r["path"]] for _, r in field if r["path"] in RIDX}
assert len(FIELD_IDX) == FC * FRW - 2
# the rest of the cloud grows outward from where the field photos landed
fld = np.array([dots[i] for i in FIELD_IDX]).mean(0)
dist = np.hypot(dots[:, 0] - fld[0], dots[:, 1] - fld[1])
grow_at = 16.9 + 2.2 * np.argsort(np.argsort(dist)) / len(R)
# alba thumbnails on the map: flowers clearly visible (chk_aw.png), held out, apart from each other and the centroids
taken = [tpos(HERO_P), tpos(HERO_W), co, cw]
POPS = []
for i in (16, 6, 26, 32, 36, 13):
    x, y = tpos(Aw[i])
    if (
        MAP[0] + 60 < x < MAP[2] - 60
        and MAP[1] + 60 < y < MAP[3] - 60
        and all(math.hypot(x - a, y - b) > 140 for a, b in taken)
    ):
        POPS.append(Aw[i])
        taken.append((x, y))
    if len(POPS) == 3:
        break
assert len(POPS) >= 2, len(POPS)

# axis
xs = np.array([r["x"] for r in R])
AX0, AX1, AXY, SX0, SX1 = 90, 990, 1020, -0.16, 0.30


def to_ax(s):
    return AX0 + (s - SX0) / (SX1 - SX0) * (AX1 - AX0)


rng = np.random.default_rng(7)
rug = np.array(
    [(to_ax(s), AXY + 30 + j) for s, j in zip(xs, rng.uniform(0, 70, len(xs)))]
)
order_in = rng.permutation(len(R)) / len(R)
AQ0, AQ1 = np.percentile(xs[kind], [5, 95])  # middle 90% of C. acaule albas


def ax_dy(t):
    return -300 * (1 - E(t, 37.0, 38.0))


bx = [(float(r["score"]) - M["mu_w"]) / M["wnorm"] for r in B]
assert SX0 < min(bx) and max(bx) < SX1, (min(bx), max(bx))
T, STEP, cols = 44, 30, {}
for i in np.argsort(bx):
    col = int((to_ax(bx[i]) - AX0) // (T + 3))
    n = cols.get(col, 0)
    cols[col] = n + 1
    B[i]["xy"] = (AX0 + col * (T + 3) + T / 2, AXY - 14 - T / 2 - n * STEP)
assert min(r["xy"][1] for r in B) - T / 2 > 470, "stacks too tall"
B_ALBA = sorted([r for r, s in zip(B, bx) if s > 0.05], key=lambda r: r["xy"][0])
assert len(B_ALBA) == 3
assert all(AQ0 < s < AQ1 for s in bx if s > 0.05), (
    "macranthos albas outside the acaule alba band"
)
b_order = [r for r in random.Random(3).sample(B, len(B)) if r not in B_ALBA] + B_ALBA
ZOOM_X = [600, 770, 940]
assert all(r["xy"][1] - T / 2 > 720 for r in B if r["xy"][0] > 500), (
    "zoomed albas would cover stacks"
)

SHOWN = [r for _, r in field] + POPS + [DTYP, DALB] + B + WALL
for r in SHOWN:
    assert "all rights reserved" not in r["attribution"] and nosa(r), r["attribution"]
lic = sorted(
    {
        "CC0"
        if "no rights reserved" in r["attribution"]
        else re.search(r"\((CC [A-Z-]+)\)", r["attribution"]).group(1)
        for r in SHOWN
    }
)
names = []
for r in SHOWN:
    if "no rights reserved" in r["attribution"]:
        continue
    a = r["attribution"].replace("(c) ", "").split(", some rights")[0]
    if a not in names:
        names.append(a)
CRED = ", ".join(names) + "."
n_alba = int(kind.sum())

G = json.load(open("data/global.json"))
GXY = np.array([G["x"], G["y"]], np.float32).T
GSP = np.array(G["species"])
N_SPECIES = len(set(G["species"]))
assert N_SPECIES == 25310, N_SPECIES
GAC = GSP == "Cypripedium acaule"
for r in R:
    assert r["path"] in G["field"], r["path"]
GROWS = np.array(
    [G["field"][r["path"]] for r in R], np.float32
)  # the 3,185 map photos, placed by umap.transform
GFLD = np.array([G["field"][r["path"]] for _, r in field], np.float32)
isl_c = np.median(GROWS, 0)
ISL = np.hypot(*(GROWS - isl_c).T) < 0.3
N_ISL = int(ISL.sum())
assert N_ISL / len(R) > 0.9, N_ISL
iq0, iq1 = np.percentile(GROWS[ISL], [2, 98], axis=0)
ph_ = max(float((iq1 - iq0).max()) * 1.6, 0.05)
gq0, gq1 = np.percentile(GXY, [0.5, 99.5], axis=0)
SR = (60, 330, 1020, 1290)  # screen rect for the gallery map
VIEW_FULL = (gq0[0], gq0[1], gq1[0], gq1[1])
VIEW_PATCH = (isl_c[0] - ph_, isl_c[1] - ph_, isl_c[0] + ph_, isl_c[1] + ph_)


def gview(
    t,
):  # focal zoom: scale changes geometrically while the island's screen point slides linearly to center
    u = E(t, 19.4, 21.4)
    vf, vp = VIEW_FULL, VIEW_PATCH
    sx = math.exp(
        lerp(
            math.log((SR[2] - SR[0]) / (vf[2] - vf[0])),
            math.log((SR[2] - SR[0]) / (vp[2] - vp[0])),
            u,
        )
    )
    sy = math.exp(
        lerp(
            math.log((SR[3] - SR[1]) / (vf[3] - vf[1])),
            math.log((SR[3] - SR[1]) / (vp[3] - vp[1])),
            u,
        )
    )
    pfx = SR[0] + (isl_c[0] - vf[0]) / (vf[2] - vf[0]) * (SR[2] - SR[0])
    pfy = SR[3] - (isl_c[1] - vf[1]) / (vf[3] - vf[1]) * (SR[3] - SR[1])
    px, py = lerp(pfx, (SR[0] + SR[2]) / 2, u), lerp(pfy, (SR[1] + SR[3]) / 2, u)
    v0 = isl_c[0] - (px - SR[0]) / sx
    v1 = isl_c[1] - (SR[3] - py) / sy
    return (v0, v1, v0 + (SR[2] - SR[0]) / sx, v1 + (SR[3] - SR[1]) / sy)


def g2s(xy, v):
    xy = np.atleast_2d(xy)
    return np.stack(
        [
            SR[0] + (xy[:, 0] - v[0]) / (v[2] - v[0]) * (SR[2] - SR[0]),
            SR[3] - (xy[:, 1] - v[1]) / (v[3] - v[1]) * (SR[3] - SR[1]),
        ],
        1,
    )


GRING = np.minimum(
    9, (np.argsort(np.argsort(np.hypot(*(GXY - isl_c).T))) * 10) // len(GXY)
)
TOPG = ["Dendrobium", "Bulbophyllum", "Caladenia", "Habenaria", "Pterostylis"]
TCOL = ["#C9A26B", "#B48AC0", "#D08C7A", "#9CC08A", "#C7C27A"]
OTHER = "#5B6B85"  # no blues: blue marks C. acaule
GEN = np.array(
    [TOPG.index(s.split()[0]) if s.split()[0] in TOPG else 5 for s in G["species"]]
)
GGROUPS = [
    (g, ring, np.where((GEN == g) & (GRING == ring) & ~GAC)[0])
    for g in range(6)
    for ring in range(10)
]
GLAB = [(g, np.median(GXY[GEN == k], 0)) for k, g in enumerate(TOPG)]
CONF = sorted(
    {
        r["binomial"]
        for r in csv.DictReader(
            open("/home/mjarnold/collect/alba_2026-11/out/confirmed_forms.csv")
        )
    }
)
assert len(CONF) == 118 and all(s_ in set(G["species"]) for s_ in CONF)
LIT = np.isin(GSP, CONF)


def mixc(h1, h2, u):
    a_, b_ = C(h1), C(h2)
    return "#%02X%02X%02X" % tuple(
        int(255 * lerp(x, y, u))
        for x, y in ((a_.fR, b_.fR), (a_.fG, b_.fG), (a_.fB, b_.fB))
    )


# Disa racemosa: all 256 photos by their score along the white direction (scores_Disa_racemosa.csv is sorted ascending)
DS = list(csv.DictReader(open("../scores_Disa_racemosa.csv")))
DTYP = json.load(open("data/disa_typical.json"))
DALB = P["Disa racemosa"]["form"]
assert (
    DS[77]["local_path"] == DTYP["local_path"]
    and DS[254]["local_path"] == DALB["local_path"]
)
_sv = np.array([float(r["score"]) for r in DS])
assert np.all(np.diff(_sv) >= 0)
DPOS, _cols = [], {}
for k_, sv in enumerate(_sv):
    x_ = SAX0 + (sv - _sv[0]) / (_sv[-1] - _sv[0]) * (SAX1 - SAX0)
    col_ = int(x_ // 9)
    n_ = _cols.get(col_, 0)
    _cols[col_] = n_ + 1
    DPOS.append((col_ * 9 + 4.5, SAXY - 12 - 8 * n_))
assert min(y for _, y in DPOS) > 850, min(y for _, y in DPOS)

SCRIPT = [
    (
        0.3,
        4.6,
        "This is the pink lady's slipper, *Cypripedium acaule*.",
    ),
    (
        4.6,
        9.0,
        "Once in a while, a plant flowers white. This is the alba form, *C. acaule* f. *albiflorum*. It lacks anthocyanin, the pigment that makes the flower pink.",
    ),
    (
        9.0,
        14.6,
        "I trained an image model to identify orchid species from photos. Color forms were never among its labels.",
    ),
    (
        14.6,
        23.8,
        "The model turns each photo into 1,792 numbers. Here are photos of all 25,310 species it knows, flattened to two dimensions. The pink lady's slipper's photos sit mostly in one tight island. Flattened on their own, its 3,185 photos spread out. The projection never saw the alba labels.",
    ),
    (
        23.8,
        28.6,
        "Colored by iNaturalist IDs of the alba form, they split along the first axis, which holds 26% of the variation in this sample: flower color.",
    ),
    (
        28.6,
        37.6,
        "The average alba minus the average pink photo gives a direction in the model's embedding space. Every photo gets a score along it.",
    ),
    (
        37.6,
        46.8,
        "On a species not used to build it, *Cypripedium macranthos*, the three albas score with the pink lady's slipper albas.",
    ),
    (
        46.8,
        56.2,
        "With Claude Code, I ranked photos along this direction in the 1,616 species with enough photos to rank. SAM 3 measured flower pigment in the top-ranked ones, and I reviewed the candidates.",
    ),
    (
        56.2,
        60.8,
        "That turned up albas in 118 species across 37 genera, already filed under their species names.",
    ),
]
CAPS = []
for a_, b_, line in SCRIPT:
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z])", line)
    tot = sum(len(x) for x in sents)
    t_ = a_
    for x in sents:
        d_ = (b_ - a_) * len(x) / tot
        CAPS.append((round(t_, 3), round(t_ + d_, 3), x))
        t_ += d_


def bg(c):
    c.drawRect(
        skia.Rect.MakeWH(W, H),
        skia.Paint(
            Shader=skia.GradientShader.MakeLinear(
                [skia.Point(0, 0), skia.Point(0, H)], [C(DARK), C("#1A1D23")]
            )
        ),
    )


def field_cam(t):
    """(focus world point, zoom) for the field camera; screen focus is (540, 825)."""
    hx, hy = fworld(*HERO_CELL)
    ax, ay = fworld(*ALBA_CELL)
    F1, F2, zb = (540.0, 525.0), (540.0, 770.0), 860 / FT
    u1, u2, u3, u4 = E(t, 1.4, 4.0), E(t, 4.7, 6.2), E(t, 7.2, 8.3), E(t, 8.7, 9.9)
    if u3 <= 0:
        F = (lerp(hx, F1[0], u1), lerp(hy, F1[1], u1))
        F = (lerp(F[0], F2[0], u2), lerp(F[1], F2[1], u2))
        return F, math.exp(lerp(math.log(zb), 0.0, u1))
    if u4 <= 0:
        return (lerp(F2[0], ax, u3), lerp(F2[1], ay, u3)), math.exp(
            lerp(0.0, math.log(zb), u3)
        )
    return (lerp(ax, F2[0], u4), lerp(ay, F2[1], u4)), math.exp(
        lerp(math.log(zb), 0.0, u4)
    )


FLY0, FLY1 = 14.6, 17.0


def fly_k(t, wx, wy):  # per-tile staggered flight progress
    s = 0.9 * ((wx * 7 + wy * 13) % 97) / 97
    return eio(seg(t, FLY0 + s, FLY0 + s + (FLY1 - FLY0 - 0.9)))


def draw(c, t):
    bg(c)
    for a, b, s in CAPS:
        caption(c, t, a, b, s)

    # ---- 1-3. the field (0-17)
    if t < 17.1:
        F, z = field_cam(t)
        dimw = E(t, 6.2, 6.7) * (1 - E(t, 8.7, 9.6))  # everything but the alba dims
        dimc = E(t, 10.0, 10.6) * (
            1 - E(t, 13.8, 14.4)
        )  # field dims evenly behind the two label cards
        pop = E(t, 10.0, 10.9) * (1 - E(t, 13.6, 14.4))
        flying = t > FLY0
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(0, 300, W, H))
        for (col, row), r in field:
            wx, wy = fworld(col, row)
            sx, sy, sz = 540 + (wx - F[0]) * z, 825 + (wy - F[1]) * z, FT * z
            special = r is HERO_P or r is HERO_W
            if special and pop > 0:
                rr = skia.RRect.MakeRectXY(
                    skia.Rect.MakeXYWH(sx - sz / 2, sy - sz / 2, sz, sz), 6, 6
                )  # empty slot it left
                c.drawRRect(
                    rr,
                    skia.Paint(
                        AntiAlias=True,
                        Style=skia.Paint.kStroke_Style,
                        StrokeWidth=2,
                        Color=C(DIM, 0.5 * pop),
                    ),
                )
                tx = 300 if r is HERO_P else 780
                sx, sy, sz = lerp(sx, tx, pop), lerp(sy, 740, pop), lerp(sz, 400, pop)
            k = fly_k(t, wx, wy) if flying else 0.0
            if k > 0:
                mx_, my_ = g2s(G["field"][r["path"]], VIEW_FULL)[0]
                sx, sy, sz = (
                    lerp(sx, mx_, k),
                    lerp(sy, my_, k),
                    lerp(sz, 6, k),
                )
            if k >= 1:
                continue  # landed: the global map draws its dot
            a = 1.0
            if r is not HERO_W:
                a *= 1 - 0.75 * dimw
            if not special:
                a *= 1 - 0.75 * dimc
            if special and t > FLY1:
                continue
            card(
                c,
                sk_img(r["path"], 900 if special else 260),
                sx,
                sy,
                sz,
                a,
                radius=8 if sz < 200 else 22,
                shadow=sz > 150,
                border=(ALBA if r is HERO_W else PINK)
                if special and (pop > 0 or k > 0.5)
                else (ALBA if r is HERO_W and dimw > 0 else None),
                bw=4,
            )
        if 6.2 < t < 7.4:
            ax, ay = fworld(*ALBA_CELL)
            sx, sy = 540 + (ax - F[0]) * z, 825 + (ay - F[1]) * z
            ph = ((t - 6.2) % 0.6) / 0.6
            c.drawCircle(
                sx,
                sy,
                FT * z * 0.72 + 30 * ph,
                skia.Paint(
                    AntiAlias=True,
                    Style=skia.Paint.kStroke_Style,
                    StrokeWidth=4,
                    Color=C(ALBA, 0.8 * (1 - ph)),
                ),
            )
        c.restore()
        text(
            c,
            "*Cypripedium acaule*",
            540,
            1290,
            36,
            DIM,
            window(t, 0.3, 1.6),
            False,
            "center",
        )
        text(
            c,
            "*C. acaule* f. *albiflorum*",
            540,
            1290,
            36,
            DIM,
            window(t, 7.9, 8.8),
            False,
            "center",
        )
        for x, cap in ((300, "pink"), (780, "alba")):
            text(c, cap, x, 990, 32, INK, pop, False, "center")
            pill(
                c,
                "label: *Cypripedium acaule*",
                x,
                1060,
                28,
                DARK,
                ACC,
                E(t, 11.0, 11.6, eout) * (1 - E(t, 13.6, 14.0)),
            )

    # ---- 4a. the whole gallery (14.6-22.4): blooms out from where the field landed; big genera tinted; zoom to C. acaule
    if 14.6 < t < 22.6:
        v = gview(t)
        zoomu = E(t, 19.4, 21.4)
        gout = 1 - 0.4 * E(t, 19.6, 21.0) - 0.6 * E(t, 21.6, 22.3)
        tint = E(t, 17.4, 18.0) * (1 - E(t, 19.0, 19.6))
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(0, 300, W, H))
        pw = 2.2 + 3 * zoomu
        for g, ring, idx in GGROUPS:
            a = E(t, 15.0 + 0.2 * ring, 15.8 + 0.2 * ring) * 0.55 * gout
            if a <= 0 or len(idx) == 0:
                continue
            colr = mixc(OTHER, TCOL[g], tint) if g < 5 else OTHER
            P_ = g2s(GXY[idx], v)
            c.drawPoints(
                skia.Canvas.kPoints_PointMode,
                [skia.Point(*p) for p in P_],
                skia.Paint(
                    AntiAlias=True,
                    StrokeWidth=pw,
                    StrokeCap=skia.Paint.kRound_Cap,
                    Color=C(colr, a),
                ),
            )
        for g, m_ in GLAB:
            ((gx, gy),) = g2s(m_, v)
            text(c, f"*{g}*", gx, gy, 30, TCOL[TOPG.index(g)], tint, True, "center")
        lnd = [
            i
            for i, ((col, row), r) in enumerate(field)
            if fly_k(t, *fworld(col, row)) >= 1
        ]
        allp = E(t, 17.0, 17.6) * (1 - E(t, 22.2, 22.5))
        if lnd and allp < 1:
            c.drawPoints(
                skia.Canvas.kPoints_PointMode,
                [skia.Point(*p) for p in g2s(GFLD[lnd], v)],
                skia.Paint(
                    AntiAlias=True,
                    StrokeWidth=5,
                    StrokeCap=skia.Paint.kRound_Cap,
                    Color=C(ACC, 1 - allp),
                ),
            )
        if allp > 0:
            ((hx_, hy_),) = g2s(
                isl_c, v
            )  # the island is ~2 px at full scale: give it a glow
            sc = (SR[2] - SR[0]) / (v[2] - v[0])
            gr = max(18.0, 0.7 * float((iq1 - iq0).max()) * sc)
            gp = skia.Paint(
                AntiAlias=True, Color=C(ACC, 0.45 * allp * (1 - E(t, 21.0, 21.6)))
            )
            gp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
            c.drawCircle(hx_, hy_, gr, gp)
            c.drawPoints(
                skia.Canvas.kPoints_PointMode,
                [skia.Point(*p) for p in g2s(GROWS, v)],
                skia.Paint(
                    AntiAlias=True,
                    StrokeWidth=4.5 + 2 * zoomu,
                    StrokeCap=skia.Paint.kRound_Cap,
                    Color=C(ACC, allp),
                ),
            )
        la = E(t, 18.4, 18.9) * (1 - E(t, 19.6, 20.0))
        if la > 0:
            ((px, py),) = g2s(isl_c, v)
            px = min(max(px, SR[0] + 44), SR[2] - 44)
            c.drawCircle(
                px,
                py,
                40,
                skia.Paint(
                    AntiAlias=True,
                    Style=skia.Paint.kStroke_Style,
                    StrokeWidth=4,
                    Color=C(ACC, la),
                ),
            )
            pill(
                c,
                "pink lady's slipper",
                min(max(px, 190), 890),
                py - 76,
                30,
                DARK,
                ACC,
                la,
            )
        c.restore()
        fa = E(t, 17.2, 17.8) * (1 - E(t, 20.8, 21.2))
        c.drawRect(
            skia.Rect.MakeLTRB(0, 1266, W, H),
            skia.Paint(
                Color=C(DARK, 0.8 * max(fa, E(t, 21.4, 21.8) * (1 - E(t, 22.2, 22.5))))
            ),
        )
        text(
            c,
            f"each dot: one photo; {N_SPECIES:,} species, up to 24 photos each (UMAP)",
            540,
            1300,
            28,
            DIM,
            fa,
            False,
            "center",
        )
        text(
            c,
            f"{N_ISL:,} of {len(R):,} photos in this island",
            540,
            1300,
            28,
            DIM,
            E(t, 21.4, 21.8) * (1 - E(t, 22.2, 22.5)),
            False,
            "center",
        )

    # ---- 4-6. the map (21-37.6): C. acaule photos alone, PCA; arrow; dots fall onto the arrow's axis
    if 22.1 < t < 47.4:
        dy, pa = push(t, None, 46.4)
        coll = E(t, 34.0, 36.0)
        fade = (1 - 0.6 * E(t, 37.6, 38.4)) * pa
        ady = ax_dy(t)
        c.save()
        c.translate(0, dy)
        for i in range(len(R)):
            u = E(t, 22.2, 22.3)
            if u <= 0:
                continue
            st = g2s(GROWS[i], VIEW_PATCH)[
                0
            ]  # each photo moves from its own place in the island to its PCA place
            m_ = E(t, 22.2 + 0.4 * order_in[i], 23.2 + 0.4 * order_in[i])
            x, y = lerp(st[0], dots[i][0], m_), lerp(st[1], dots[i][1], m_)
            col = E(t, sweep_at[i], sweep_at[i] + 0.3)
            tgt = (0.96, 0.96, 0.93) if kind[i] else (0.88, 0.44, 0.61)
            rgb = [lerp(a, b, col) for a, b in zip((0.62, 0.64, 0.68), tgt)]
            if t < 23.6:
                rgb = [
                    lerp(a_, b_, E(t, 22.6, 23.6))
                    for a_, b_ in zip((0.49, 0.70, 1.0), rgb)
                ]
            al = (0.95 if kind[i] else 0.85) * u * fade * (1 - 0.45 * coll)
            if coll > 0:
                k = eio(clamp(coll * 1.3 - 0.3 * order_in[i]))
                x, y = lerp(x, rug[i][0], k), lerp(y, rug[i][1] + ady, k)
            c.drawCircle(
                x,
                y,
                lerp(4.6, 3.6, coll) * (1 + 0.6 * (1 - u)),
                skia.Paint(AntiAlias=True, Color=skia.Color4f(*rgb, al)),
            )
        mo = 1 - E(t, 33.4, 34.0)
        la = E(t, 24.6, 25.4) * mo
        if la > 0:
            c.drawCircle(96, 1168, 10, skia.Paint(AntiAlias=True, Color=C(PINK, la)))
            text(c, "pink", 116, 1180, 34, INK, la, False)
            c.drawCircle(236, 1168, 10, skia.Paint(AntiAlias=True, Color=C(ALBA, la)))
            text(c, "alba (f. *albiflorum*)", 256, 1180, 34, INK, la, False)
        text(
            c,
            "2D projection (PCA), made without the alba labels",
            70,
            1250,
            32,
            DIM,
            E(t, 23.4, 24.0) * mo,
            False,
        )
        text(
            c,
            f"albas oversampled here: {n_alba:,} of {len(R):,} photos; in the wild they are rare",
            70,
            1296,
            28,
            DIM,
            E(t, 25.4, 26.0) * mo,
            False,
        )
        for k, r in enumerate(POPS):
            u = clamp(E(t, 25.6 + 0.3 * k, 26.4 + 0.3 * k, eback)) * mo
            x, y = tpos(r)
            card(c, sk_img(r["path"], 300), x, y, 96 * u, u, border=ALBA, bw=3)
        if t > 23.4:
            for r in (HERO_P, HERO_W):
                x, y = tpos(r)
                card(
                    c,
                    sk_img(r["path"], 900),
                    x,
                    y,
                    74,
                    mo * E(t, 23.4, 24.0),
                    border=ALBA if r is HERO_W else PINK,
                    bw=3,
                )
        ca = clamp(E(t, 29.0, 29.8, eback)) * (1 - E(t, 33.6, 34.2))
        if ca > 0:
            for (x, y), lab, colr in (
                (co, "average pink", PINK),
                (cw, "average alba", ALBA),
            ):
                c.drawCircle(
                    x, y, 20 * ca, skia.Paint(AntiAlias=True, Color=C(DARK, ca))
                )
                c.drawCircle(
                    x,
                    y,
                    20 * ca,
                    skia.Paint(
                        AntiAlias=True,
                        Style=skia.Paint.kStroke_Style,
                        StrokeWidth=6,
                        Color=C(colr, ca),
                    ),
                )
                pill(c, lab, x, y - 64, 30, DARK, colr, ca)
        arrow(
            c,
            co[0] + 24,
            co[1],
            cw[0] - 24,
            cw[1],
            E(t, 30.4, 31.6),
            ACC,
            9,
            30,
            1 - E(t, 33.6, 34.2),
        )
        aa = E(t, 34.8, 35.8) * pa
        if aa > 0:
            band = E(t, 39.0, 39.8) * pa
            arrow(
                c, AX0, AXY + ady, AX1 + 20, AXY + ady, E(t, 34.4, 35.4), ACC, 6, 24, pa
            )
            text(c, "pinker", AX0, AXY + ady + 142, 34, PINK, aa, True)
            text(c, "whiter", AX1 + 20, AXY + ady + 142, 34, ALBA, aa, True, "right")
            ea = aa * E(t, 35.6, 36.2) * (1 - E(t, 37.0, 37.5))
            for r in (HERO_P, HERO_W):  # the two opening photos, at their own scores
                xq = to_ax(M["test"][r["path"]]["x"])
                c.drawLine(
                    xq,
                    AXY + ady - 30,
                    xq,
                    AXY + ady - 6,
                    skia.Paint(
                        AntiAlias=True,
                        Color=C(ALBA if r is HERO_W else PINK, ea),
                        StrokeWidth=3,
                    ),
                )
                card(
                    c,
                    sk_img(r["path"], 900),
                    xq,
                    AXY + ady - 110,
                    150,
                    ea,
                    border=ALBA if r is HERO_W else PINK,
                    bw=4,
                )
            text(
                c,
                "dots: 3,185 *C. acaule* photos, scored along the arrow",
                540,
                AXY + ady + 190,
                30,
                DIM,
                aa * (1 - E(t, 39.0, 39.8)),
                False,
                "center",
            )
            if band > 0:  # bracket under the rug, label in the footnote's place
                x0b, x1b, yb = to_ax(AQ0), to_ax(AQ1), AXY + ady + 112
                pb = skia.Paint(
                    AntiAlias=True,
                    Style=skia.Paint.kStroke_Style,
                    StrokeWidth=4,
                    Color=C(ALBA, band),
                )
                pth = skia.Path()
                pth.moveTo(x0b, yb - 10)
                pth.lineTo(x0b, yb)
                pth.lineTo(x1b, yb)
                pth.lineTo(x1b, yb - 10)
                c.drawPath(pth, pb)
                c.drawLine((x0b + x1b) / 2, yb, (x0b + x1b) / 2, yb + 44, pb)
                text(
                    c,
                    "where *C. acaule* albas score",
                    (x0b + x1b) / 2,
                    AXY + ady + 190,
                    30,
                    ALBA,
                    band,
                    True,
                    "center",
                )
        c.restore()

    # ---- 7. C. macranthos (37.6-47.2)
    if 37.6 < t < 47.4:
        dy, pa = push(t, None, 46.4)
        c.save()
        c.translate(0, dy)
        for k, r in enumerate(b_order):
            s0 = 38.4 + 0.06 * k if r not in B_ALBA else 41.2 + 0.5 * B_ALBA.index(r)
            u = E(t, s0, s0 + 0.45, eout)
            if u <= 0:
                continue
            x, y = r["xy"]
            card(
                c,
                sk_img(IMG + r["local_path"], 200),
                x,
                lerp(y - 260, y, u),
                T,
                u * pa,
                radius=6,
                shadow=False,
                border=ACC if (r in B_ALBA and t > 42.4) else None,
                bw=3,
            )
        text(
            c,
            "photos: *Cypripedium macranthos*",
            1010,
            440,
            34,
            ACC,
            E(t, 37.8, 38.4) * pa,
            True,
            "right",
        )
        z = E(t, 42.6, 43.6)
        for k, r in enumerate(B_ALBA):
            if z <= 0:
                break
            x, y = r["xy"]
            tx, ty = ZOOM_X[k], 610
            c.drawLine(
                x,
                y - T / 2,
                lerp(x, tx, z),
                lerp(y - T / 2, ty + 80, z),
                skia.Paint(AntiAlias=True, Color=C(ACC, 0.7 * z * pa), StrokeWidth=2),
            )
            card(
                c,
                sk_img(IMG + r["local_path"], 500),
                lerp(x, tx, z),
                lerp(y, ty, z),
                lerp(T, 160, z),
                z * pa,
                border=ACC,
                bw=4,
            )
        c.restore()

    # ---- 8. one species, all its photos (46.8-56.2): Disa racemosa ranked; the alba at the top; pigment; reviewed
    if 46.8 < t < 57.0:
        dy, pa = push(t, 46.8, 56.0)
        c.save()
        c.translate(0, dy)
        text(
            c,
            "*Disa racemosa*: 256 photos, ranked along the white direction",
            540,
            430,
            34,
            INK,
            pa * E(t, 47.0, 47.6),
            False,
            "center",
        )
        arrow(
            c,
            SAX0 - 60,
            SAXY,
            SAX1 + 80,
            SAXY,
            E(t, 47.0, 47.8),
            ACC,
            6,
            24,
            pa * E(t, 47.0, 47.4),
        )
        la = pa * E(t, 47.4, 48.0)
        text(c, "lower score", SAX0, SAXY + 50, 28, DIM, la, False, "center")
        text(c, "higher (whiter)", SAX1, SAXY + 50, 28, DIM, la, False, "center")
        cu = E(t, 49.0, 49.6, eback)
        for k, (x, y) in enumerate(DPOS):
            u = E(t, 47.4 + 1.4 * k / len(DPOS), 47.8 + 1.4 * k / len(DPOS), eout)
            if u <= 0:
                continue
            sp_ = k in (77, 254)
            colr = ALBA if k == 254 else PINK if k == 77 else "#8C6A86"
            c.drawCircle(
                x,
                lerp(y - 160, y, u),
                3.8 + (3.5 * clamp(cu) if sp_ else 0),
                skia.Paint(AntiAlias=True, Color=C(colr, u * pa)),
            )
        for k, r, cx, lab in (
            (77, DTYP, 300, "typical: rank 78 of 256"),
            (254, DALB, 780, "alba: rank 255 of 256"),
        ):
            if cu <= 0:
                break
            dx, dy_ = DPOS[k]
            c.drawLine(
                cx,
                842,
                dx,
                dy_ - 10,
                skia.Paint(
                    AntiAlias=True,
                    Color=C(ALBA if k == 254 else PINK, 0.7 * clamp(cu) * pa),
                    StrokeWidth=2,
                ),
            )
            card(
                c,
                sk_img(IMG + r["local_path"], 600),
                cx,
                645,
                250 * clamp(cu, 0, 1.2),
                clamp(cu) * pa,
                border=ALBA if k == 254 else PINK,
                bw=4,
            )
            text(c, lab, cx, 500, 28, INK, clamp(cu) * pa, False, "center")
        pu = E(t, 52.0, 52.8) * pa
        if pu > 0:
            for cx, pv, pl in (
                (
                    300,
                    float(PIG["Disa racemosa"]["species_median_pigment"]),
                    "species median",
                ),
                (780, float(PIG["Disa racemosa"]["photo_pigment"]), "this photo"),
            ):
                c.drawRoundRect(
                    skia.Rect.MakeXYWH(cx - 130, 786, 260, 14),
                    8,
                    8,
                    skia.Paint(AntiAlias=True, Color=C("#2C3038", pu)),
                )
                c.drawRoundRect(
                    skia.Rect.MakeXYWH(
                        cx - 130, 786, max(14, 260 * pv * E(t, 52.2, 53.2)), 16
                    ),
                    8,
                    8,
                    skia.Paint(AntiAlias=True, Color=C(PINK, pu)),
                )
                text(
                    c,
                    f"flower pigment {pv:.2f} ({pl})",
                    cx,
                    828,
                    26,
                    DIM,
                    pu,
                    False,
                    "center",
                )
        ru = clamp(E(t, 54.4, 55.0, eback)) * pa
        pill(c, "reviewed: alba", 780, 735, 30, DARK, GOOD, ru)
        c.restore()

    # ---- 9. wall of confirmed albas (56.2-60.8), then the 118 species lit on the gallery map
    if 56.2 < t < 61.4:
        dy, pa = push(t, 56.2, 60.4)
        c.save()
        c.translate(0, dy)
        rows = [WALL[0:4], WALL[4:8], WALL[8:11]]
        for ri, row in enumerate(rows):
            for ci, r in enumerate(row):
                k = sum(len(x) for x in rows[:ri]) + ci
                x = 540 + (ci - (len(row) - 1) / 2) * 194
                y = 440 + 85 + ri * 206
                u = E(t, 56.5 + 0.09 * k, 57.1 + 0.09 * k, eback)
                card(
                    c,
                    sk_img(r["path"], 400),
                    x,
                    y,
                    170 * clamp(u, 0, 1.2),
                    clamp(u) * pa,
                    radius=16,
                    border=ALBA,
                    bw=3,
                )
                g_, e_ = r["species"].split()[0], r["species"].split()[1]
                text(
                    c,
                    f"*{g_[0]}. {e_}*",
                    x,
                    y + 106,
                    20,
                    DIM,
                    clamp(u) * pa,
                    False,
                    "center",
                )
        if t > 57.6:
            n = int(round(118 * E(t, 57.6, 59.0, eout)))
            text(c, f"{n}", 540, 1160, 110, ALBA, pa, True, "center")
            text(
                c,
                "species with albas, across 37 genera",
                540,
                1214,
                36,
                INK,
                pa * E(t, 58.4, 59.0),
                False,
                "center",
            )
            text(
                c,
                "shown: 11 with CC BY or CC0 photos",
                540,
                1262,
                28,
                DIM,
                pa * E(t, 58.6, 59.2),
                False,
                "center",
            )
        c.restore()
    if 60.4 < t < 64.0:
        a = E(t, 60.8, 61.4) * (1 - E(t, 63.3, 63.7))
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(0, 300, W, H))
        for g, ring, idx in GGROUPS:
            if len(idx):
                c.drawPoints(
                    skia.Canvas.kPoints_PointMode,
                    [skia.Point(*p) for p in g2s(GXY[idx], VIEW_FULL)],
                    skia.Paint(
                        AntiAlias=True,
                        StrokeWidth=2.2,
                        StrokeCap=skia.Paint.kRound_Cap,
                        Color=C(OTHER, 0.35 * a),
                    ),
                )
        lu = a * E(t, 61.0, 62.0)
        c.drawPoints(
            skia.Canvas.kPoints_PointMode,
            [skia.Point(*p) for p in g2s(GXY[LIT], VIEW_FULL)],
            skia.Paint(
                AntiAlias=True,
                StrokeWidth=5,
                StrokeCap=skia.Paint.kRound_Cap,
                Color=C(ALBA, lu),
            ),
        )
        c.restore()
        c.drawRect(
            skia.Rect.MakeLTRB(0, 1266, W, H), skia.Paint(Color=C(DARK, 0.8 * lu))
        )
        text(
            c,
            f"white: the 118 species with albas, among all {N_SPECIES:,}",
            540,
            1300,
            28,
            DIM,
            lu,
            False,
            "center",
        )

    # ---- 10. credits (63.6-66)
    if t > 63.4:
        a = E(t, 63.6, 64.2)
        text(c, "Advent of Claude Science, day 2", 70, 340, 34, DIM, a, False)
        text(
            c, "github.com/musharna · made with Claude Code", 70, 392, 30, INK, a, True
        )
        text(
            c,
            "Models: fine-tuned BioCLIP 2 and 2.5 (Imageomics) · Voice: elevenlabs.io",
            70,
            440,
            26,
            INK,
            a,
            True,
        )
        text(
            c,
            "Photos (cropped): iNaturalist, " + " / ".join(lic),
            70,
            490,
            26,
            INK,
            a,
            True,
        )
        lines, _, _ = layout(CRED, 21, 940, False)
        y = 532
        for ws, lw in lines:
            text(c, " ".join(w for w, _, _ in ws), 70, y, 21, DIM, a, False, maxw=4000)
            y += 27
        assert y < H - 20, y


# ---------- timing ----------
if os.environ.get("WARP"):
    _W = json.load(open(os.environ["WARP"]))
    _V, _D = zip(*_W["anchors"])
    VTOTAL, OUT = _W["total"], _W["out"]
else:
    _V, _D, v_ = [0.0], [T0], CAPS[0][0]
    for i, (a_, b_, x) in enumerate(CAPS):
        _V.append(v_)
        _D.append(a_)
        nxt = CAPS[i + 1][0] if i + 1 < len(CAPS) else 63.4
        v_ += max(len(x.replace("*", "")) / 15.5 + 0.35, (nxt - a_) * 0.75)
    _V.append(v_)
    _D.append(63.4)
    _V.append(v_ + 3.5)
    _D.append(T_END)
    VTOTAL, OUT = _V[-1], "day2f_preview.mp4"


def warp(v):
    return float(np.interp(v, _V, _D))


arr = np.zeros((H, W, 4), np.uint8)
surf = skia.Surface(arr)
if PREVIEW:
    for s in PREVIEW:
        with surf as c:
            draw(c, s)
        Image.fromarray(arr.copy(), "RGBA").convert("RGB").save(
            f"pf_{s + 10:05.1f}.png"
        )
    json.dump(  # per-scene photo credits, for stills cut from previews
        {
            k: [r["attribution"] for r in v]
            for k, v in dict(
                pca=[HERO_P, HERO_W] + POPS, disa=[DTYP, DALB], wall=WALL
            ).items()
        },
        open("data/still_credits.json", "w"),
        indent=1,
    )
    print(
        "previews",
        PREVIEW,
        "licenses",
        lic,
        "photographers",
        len(names),
        "est total",
        round(VTOTAL, 1),
    )
    sys.exit(0)
ff = subprocess.Popen(
    [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        OUT,
    ],
    stdin=subprocess.PIPE,
)
N = int(VTOTAL * FPS)
for f in range(N):
    with surf as c:
        draw(c, warp(f / FPS))
    ff.stdin.write(arr.tobytes())
    if f % 600 == 0:
        print("frame", f, "/", N, flush=True)
ff.stdin.close()
assert ff.wait() == 0
print(
    "done", OUT, N, "frames", round(N / FPS, 1), "s;", len(names), "photographers;", lic
)
