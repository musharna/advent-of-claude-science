"""Day 21 video: 19 plant species with white and colored flowers, placed by how much less DFR or ANS RNA the white one has.
In: ../result_main.json, ../photos/tiles/, ../photos/credits.tsv. Out: day21.mp4 (1080x1350, 30 fps).
Run: python -I day21.py [t ...]   (times = stills in stills/)"""
import contextlib
import csv
import functools
import json
import math
import os
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S
from style import SANS, SANS_B, SANS_SB, SERIF_I, E

W, H = S.W, S.H
BG, CREAM, DIMT, MINT, TAN = (18, 24, 22), (243, 239, 228), (158, 168, 160), (140, 214, 180), (232, 178, 110)
ROOT = os.path.dirname(HERE)
NAMES = {
    "Chrysanthemum morifolium": "Chrysanthemum", "Glossodia major": "Waxlip orchid", "Nicotiana alata": "Flowering\ntobacco",
    "Onobrychis viciifolia": "Sainfoin", "Orychophragmus violaceus": "Chinese\nviolet cress", "Platycodon grandiflorus": "Balloon flower",
    "Raphanus sativus": "Radish", "Solanum tuberosum": "Potato", "Verbena stricta": "Hoary vervain", "Nelumbo nucifera": "Lotus",
    "Cornus florida": "Dogwood", "Scutellaria baicalensis": "Skullcap", "Iris bulleyana": "Iris", "Gossypium hirsutum": "Cotton",
    "Macadamia integrifolia": "Macadamia", "Rhododendron dauricum": "Rhododendron", "Rhododendron x pulchrum": "Azalea",
    "Prunus mume": "Flowering plum", "Rosa rugosa": "Rugosa rose"}
UNCLEAR = {"Nelumbo nucifera", "Cornus florida", "Scutellaria baicalensis"}

R = json.load(open(os.path.join(ROOT, "result_main.json")))
DROP = {s: -min(R[s]["genes"][g][0] for g in ("DFR", "ANS")) for s in NAMES}  # log2, bigger drop of the two genes
LOW = [s for s in NAMES if R[s]["call"] in ("DFR", "ANS", "both")]
REST = [s for s in NAMES if s not in LOW and s not in UNCLEAR]
assert (len(LOW), len(REST), len(UNCLEAR)) == (9, 7, 3) and {s for s in R if R[s]["call"] != "cannot tell"} == set(NAMES)
assert all(DROP[s] >= 2 for s in LOW) and all(DROP[s] < 1 for s in REST) and all(1 < DROP[s] < 2.2 for s in UNCLEAR)
CRED = {(r["species"], r["color"]): r for r in csv.DictReader(open(os.path.join(ROOT, "photos", "credits.tsv")), delimiter="\t")}

GA = [1.0]


@contextlib.contextmanager
def fade(a):
    old = GA[0]
    GA[0] = old * max(0.0, min(1.0, a))
    try:
        yield
    finally:
        GA[0] = old


def text(c, s, x, y, size, tf=SANS, col=CREAM, a=1.0, align="left"):
    return S.text(c, s, x, y, size, tf, col, a * GA[0], align)


def paint(col, a=1.0, stroke=None):
    p = skia.Paint(AntiAlias=True, Color4f=S.C(col, a * GA[0]))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
    return p


def tile(sp, color):
    return os.path.join(ROOT, "photos", "tiles", f"{sp.replace(' ', '_')}_{color}.jpg")


@functools.lru_cache(None)
def img(sp, color, w, h):
    return S.photo(tile(sp, color), w, h)


def token(c, sp, x, y, d, a=1.0, ring=None, dashed=False):
    """One species: a circle, white flower on the left half and colored flower on the right half."""
    r = d / 2
    c.save()
    p = skia.Path()
    p.addCircle(x, y, r)
    c.clipPath(p, skia.ClipOp.kIntersect, True)
    for color, x0 in (("white", x - r), ("colored", x)):
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(x0, y - r, r, d))
        c.drawImageRect(img(sp, color, 300, 300), skia.Rect.MakeXYWH(x0 - r / 2, y - r, d, d),
                        skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True, Alphaf=a * GA[0]))
        c.restore()
    c.drawRect(skia.Rect.MakeXYWH(x - 1, y - r, 2, d), paint(BG, a))
    c.restore()
    if ring:
        q = paint(ring, a, 4)
        if dashed:
            q.setPathEffect(skia.DashPathEffect.Make([9, 7], 0))
        c.drawCircle(x, y, r + 1, q)


def title(c, lines, y, size, a=1.0):
    for k, s in enumerate(lines):
        text(c, s, 60, y + k * size * 1.12, size, SERIF_I, CREAM, a)


def credit(sp, color):
    r = CRED[(sp, color)]
    who = r["author"].split(" (")[0].split(",")[0].strip()
    return who.replace("Photo by ", ""), r["license"].replace("Public domain", "public domain").replace("CC0 1.0", "CC0")


# ------------------------------------------------------------------ scene 1: one pair
def s1(c, t):
    sp = "Glossodia major"
    z = 1.0 + 0.04 * E(t, 0, 4)
    for color, x in (("white", 0), ("colored", 542)):
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(x, 330, 538, 830))
        w, h = 538 * z, 830 * z
        c.drawImageRect(img(sp, color, 1076, 1660), skia.Rect.MakeXYWH(x + 269 - w / 2, 745 - h / 2, w, h),
                        skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True, Alphaf=GA[0]))
        c.restore()
    title(c, ["What's different inside", "a white flower?"], 140, 84)
    text(c, "The same wild orchid, Glossodia major, in white and in purple", 60, 1216, 30, SANS, CREAM)
    (a, la), (b, lb) = credit(sp, "white"), credit(sp, "colored")
    text(c, f"Photos: {a} ({la}) · {b} ({lb})", 60, 1262, 22, SANS, DIMT)


# ------------------------------------------------------------------ scene 2: what is measured
def cpm(sp, gene):
    out = {}
    for line in open(os.path.join(ROOT, "main", "runs.tsv")):
        s, g, _, run = line.split("\t")[:4]
        if s.replace("_", " ") == sp:
            hits = [x.split("\t")[1:3] for x in open(os.path.join(ROOT, "main", "hits", run + ".tsv"))]
            k = sum(h[0].split("|")[0] == gene and float(h[1]) >= 65 for h in hits)
            out.setdefault(g, []).append(k / len(hits) * 1e6)
    return {g: float(np.mean(v)) for g, v in out.items()}


EX = {g: cpm("Glossodia major", g) for g in ("DFR", "ANS")}


def s2(c, t):
    title(c, ["Two genes that help make", "flower color: DFR and ANS"], 140, 72)
    text(c, "RNA is a gene's working copy. How much is in each flower?", 60, 312, 34, SANS, DIMT)
    top = max(max(v.values()) for v in EX.values())
    for k, gene in enumerate(("DFR", "ANS")):
        y = 470 + k * 400
        with fade(E(t, 0.5 + 0.9 * k, 1.0 + 0.9 * k)):
            text(c, gene, 60, y, 48, SANS_B, CREAM)
            for j, (color, col) in enumerate((("colored", (150, 110, 220)), ("white", CREAM))):
                yy = y + 36 + j * 112
                c.save()
                p = skia.Path()
                p.addCircle(106, yy + 46, 46)
                c.clipPath(p, skia.ClipOp.kIntersect, True)
                c.drawImageRect(img("Glossodia major", color, 300, 300), skia.Rect.MakeXYWH(60, yy, 92, 92),
                                skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True, Alphaf=GA[0]))
                c.restore()
                full = 560 * EX[gene][color] / top
                w = full * E(t, 0.7 + 0.9 * k + 0.2 * j, 1.7 + 0.9 * k + 0.2 * j)
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(180, yy + 18, max(w, 2), 56), 6, 6), paint(col))
        fold = 2 ** -R["Glossodia major"]["genes"][gene][0]
        lab = f"{fold:.0f}x less" if fold >= 2 else "about the same"
        text(c, lab, 180 + 560 * EX[gene]["white"] / top + 24, y + 36 + 112 + 58, 38, SANS_SB, MINT if fold >= 4 else DIMT,
             E(t, 1.9 + 0.9 * k, 2.3 + 0.9 * k))


# ------------------------------------------------------------------ scene 3: all species
TOP, UNIT, D = 312, 94, 108
AX = 190


def ypos(v):
    return TOP + (v + 1.6) * UNIT


def swarm():
    """Exact depth on the axis; the column only avoids overlap."""
    cols = [268, 432, 596, 760, 924]
    pos = {}
    for n, s in enumerate(sorted(NAMES, key=lambda s: DROP[s])):
        y = ypos(DROP[s])
        def room(x):
            return min([math.hypot((x - px) * 0.95, (y - py)) for px, py in pos.values()] or [9e9])
        x = max(cols, key=lambda x: (min(room(x), 170), -abs(x - cols[(n * 2) % 5])))
        pos[s] = (x, y)
    return pos


POS = swarm()
GRID = {}
by_depth = sorted(NAMES, key=lambda s: POS[s][1])
rows = [sorted(by_depth[i:i + 4], key=lambda s: POS[s][0]) for i in range(0, len(by_depth), 4)]
SEQ = [s for row in rows for s in row]  # grid order follows final depth, so paths hardly cross
for i, s in enumerate(SEQ):
    r, k = divmod(i, 4)
    GRID[s] = (165 + k * 250 + (125 if r == 4 else 0), 318 + r * 203)


def s3(c, t):
    move = 2.6  # when the circles start to fall
    a0 = 1 - E(t, move - 0.4, move)
    with fade(a0):
        title(c, ["19 plants that come in", "white and in color"], 110, 66)
    with fade(E(t, move + 0.1, move + 0.6)):
        title(c, ["In 9 of 19, the white flower had", "at least 4x less RNA for DFR or ANS"], 96, 58)
        text(c, "White vs. colored, for whichever gene drops more", 60, 216, 30, SANS, DIMT)
    with fade(E(t, move + 1.2, move + 1.8)):  # the axis appears once the circles have left the label column
        c.drawRect(skia.Rect.MakeXYWH(0, ypos(2), W, H - ypos(2) - 66), paint(MINT, 0.09))
        c.drawRect(skia.Rect.MakeXYWH(AX, ypos(2) - 1.5, W - AX, 3), paint(MINT, 0.9))
        for v, lab in ((-1, "2x more"), (0, "same"), (1, "2x less"), (2, "4x less"), (4, "16x less"), (6, "64x less")):
            text(c, lab, 60, ypos(v) + 9, 27, SANS_SB if v == 2 else SANS, MINT if v == 2 else DIMT)
            if v != 2:
                c.drawRect(skia.Rect.MakeXYWH(AX, ypos(v), W - AX, 1.5), paint(DIMT, 0.22))
    for i, s in enumerate(SEQ):
        delay = move + 0.05 * (len(SEQ) - 1 - i)  # deepest first
        u = E(t, delay, delay + 1.3)
        (x0, y0), (x1, y1) = GRID[s], POS[s]
        d = 158 + (D - 158) * u
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        inn = E(t, 0.05 * i - 0.4, 0.05 * i)
        done = E(t, move + 2.3, move + 2.8)
        ring = MINT if s in LOW else TAN if s in UNCLEAR else CREAM
        with fade(inn):
            token(c, s, x, y, d)
            if ring:
                with fade(done):
                    token_ring(c, x, y, d, ring, s in UNCLEAR)
            text(c, NAMES[s].replace("\n", " "), x, y + d / 2 + 26, 24, SANS, CREAM, 1 - E(u, 0, 0.12), "center")
            for k, part in enumerate(NAMES[s].split("\n")):
                text(c, part, x, y + d / 2 + 26 + 25 * k, 26, SANS, CREAM, E(u, 0.85, 1), "center")
    with fade(E(t, move + 2.6, move + 3.0)):
        text(c, "9", 560, 1236, 104, SANS_B, MINT)
        text(c, "at least", 632, 1192, 30, SANS_SB, MINT)
        text(c, "4x less", 632, 1230, 30, SANS_SB, MINT)
    with fade(E(t, move + 3.8, move + 4.2)):
        text(c, "7", 716, 352, 104, SANS_B, CREAM)
        text(c, "neither gene", 788, 308, 30, SANS_SB, CREAM)
        text(c, "even halved", 788, 346, 30, SANS_SB, CREAM)
    with fade(E(t, move + 5.0, move + 5.4)):
        token_ring(c, 838, 1228, 40, TAN, True)
        text(c, "3 unclear:", 874, 1220, 28, SANS_SB, TAN)
        text(c, "too close to call", 874, 1252, 25, SANS_SB, TAN)


def token_ring(c, x, y, d, col, dashed):
    q = paint(col, 1, 4)
    if dashed:
        q.setPathEffect(skia.DashPathEffect.Make([9, 7], 0))
    c.drawCircle(x, y, d / 2 + 1, q)


def s4(c, t):
    title(c, ["Less RNA doesn't prove", "why they're white."], 104, 62)
    text(c, "Code, data, rules and later changes:", 60, 236, 28, SANS, DIMT)
    text(c, "github.com/musharna/advent-of-claude-science", 60, 276, 30, SANS_SB, MINT)
    text(c, "5 more species could not be read. Photos (white / colored; some are other varieties):", 60, 332, 23, SANS_SB, CREAM)
    for i, s in enumerate(sorted(NAMES, key=lambda s: NAMES[s])):
        (a, la), (b, lb) = credit(s, "white"), credit(s, "colored")
        y = 376 + i * 47
        text(c, NAMES[s].replace("\n", " "), 60, y, 21, SANS_SB, CREAM)
        text(c, f"{a}, {la}" if (a, la) == (b, lb) else f"{a}, {la} / {b}, {lb}", 300, y, 20, SANS, DIMT)


SCENES = [(s1, 3.2), (s2, 7.6), (s3, 15.0), (s4, 5.6)]
TOTAL = sum(d for _, d in SCENES)
XF = 0.22


def draw(c, t):
    c.clear(S.C(BG))
    t0 = 0
    for k, (fn, d) in enumerate(SCENES):
        if t0 <= t < t0 + d or (k == len(SCENES) - 1 and t >= t0):
            tau = t - t0
            a = 1.0 if k == 0 else E(tau, 0, XF)
            if k < len(SCENES) - 1:
                a *= 1 - E(tau, d - XF, d)
            with fade(a):
                fn(c, tau)
        t0 += d
    S.text(c, "Advent of Claude Science · Day 21", W / 2, H - 26, 22, SANS_SB, DIMT, 1, "center")


if __name__ == "__main__":
    S.HERE, S.PAPER = HERE, BG
    stills = [float(a) for a in sys.argv[1:]]
    S.write(draw, TOTAL, "day21.mp4", stills or None)
