"""Day 23 video: two guesses, all 142 pairs as a wheel, then a color filter on three flowers.
In: cards/ and colors.json (cards.py). Run: python day23.py [t ...]   (with times in seconds, saves those frames)"""

import json
import math
import os
import sys

import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S
from style import SANS, SANS_SB, SERIF_I, C, E

W, H = S.W, S.H
S.PAPER = (38, 44, 41)
CREAM, SOFT, GOLD = (243, 238, 225), (166, 178, 170), (238, 194, 96)
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
T = json.load(open(os.path.join(HERE, "colors.json")))
BY = {t["sheet"]: t for t in T}
WILLOW, WHITE, BLUE = "5107304311", "4520747190", "5210323349"
LILY, MATTED = "5135406309", "5938779305"
IM = {}


def img(s, k):
    if (s, k) not in IM:
        IM[s, k] = skia.Image.open(os.path.join(HERE, "cards", f"{s}_{k}.jpg"))
    return IM[s, k]


def text(c, s, x, y, size, tf=SANS, col=CREAM, a=1.0):
    S.text(c, s, x, y, size, tf, col, a, "center")


def lines(c, L, y, size, lead, tf=SANS, col=CREAM, a=1.0):
    for i, s in enumerate(L):
        text(c, s, 540, y + i * lead, size, tf, col, a)


def title(c, L, a):
    lines(c, L, 84, 54, 64, SERIF_I, CREAM, a)


def card(c, im, x, y, w, h, a=1.0, x0=0.0, x1=1.0):
    """Picture in a rounded card; only the part between the shares x0 and x1 of its width."""
    if a <= 0.003 or x1 <= x0:
        return
    c.save()
    c.clipRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 22, 22),
        skia.ClipOp.kIntersect,
        True,
    )
    c.clipRect(skia.Rect.MakeLTRB(x + w * x0, y, x + w * x1, y + h))
    k = max(w / im.width(), h / im.height())
    iw, ih = im.width() * k, im.height() * k
    at = skia.Rect.MakeXYWH(x + (w - iw) / 2, y + (h - ih) / 2, iw, ih)
    c.drawImageRect(im, at, SMOOTH, skia.Paint(AntiAlias=True, Alphaf=min(a, 1)))
    c.restore()


def bar(c, x, y, h, a):
    c.drawRect(skia.Rect.MakeXYWH(x - 3, y, 6, h), skia.Paint(Color4f=C(GOLD, a)))


def chip(c, x, y, r, col, a, letter=None, ring=0.0):
    c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    if ring > 0:
        p = skia.Paint(
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=6,
            Color4f=C(GOLD, a * ring),
        )
        c.drawCircle(x, y, r + 10, p)
    if letter:
        text(c, letter, x, y + r + 50, 40, SANS_SB, CREAM, a)


# ---- times (s)
Q2, WH, TAN, VIV, DM, GW, END = 8.0, 15.8, 20.2, 25.8, 29.6, 43.8, 48.6
TOTAL = 52.7
TP = (
    "Sheet: Te Papa, CC BY 4.0.",
    "Photo: naturewatchwidow, iNaturalist, CC BY 4.0.",
)
NSW = (
    "Sheet: National Herbarium of NSW, CC BY 4.0.",
    "Photo: Thomas Mesaglio, iNaturalist, CC BY 4.0.",
)
LEON = (
    "Sheet: Te Papa, CC BY 4.0.",
    "Photo: Leon Perrie, iNaturalist, CC BY 4.0.",
)
YELLOW, PINK, VIOLET, PALE = (
    (236, 208, 52),
    (217, 128, 190),
    (104, 92, 214),
    (246, 246, 244),
)
QUIZ = [
    (
        0.0,
        Q2,
        WILLOW,
        WILLOW,
        (VIOLET, BY[WILLOW]["living"], PALE),
        1,
        "Pink. It dried purple.",
        "Great willowherb",
    ),
    (Q2, WH, WHITE, WHITE, (YELLOW, PINK, PALE), 2, "Mostly white. It dried tan.", "White ramping-fumitory"),
]


def credit(c, who, change, a):
    text(c, who[0], 540, 1296, 24, SANS, SOFT, a)
    text(c, who[1] + " " + change, 540, 1326, 24, SANS, SOFT, a)


def quiz(c, t):
    for b, e, s, key, cols, right, answer, name in QUIZ:
        u, rev = t - b, 3.9
        a = (E(u, -0.3, 0.1) if b else 1) * (1 - E(t, e - 0.4, e))
        if a <= 0 or u < -0.35:
            continue
        r = E(u, rev, rev + 0.7)
        words = (E(u, 0, 0.3) if b else 1) * (1 - E(t, e - 0.4, e - 0.05))
        lines(
            c,
            ["What color was this", "flower alive?"],
            104,
            72,
            80,
            SERIF_I,
            CREAM,
            words * (1 - E(u, rev, rev + 0.3)),
        )
        w = words * E(u, rev + 0.3, rev + 0.65)
        text(c, answer, 540, 112, 70, SERIF_I, CREAM, w)
        text(c, name + ".", 540, 172, 38, SANS, CREAM, w)
        text(c, "The living one may be another plant.", 540, 220, 38, SANS, CREAM, w)
        x, y, w, h = 175 - 148 * r, 236 + 26 * r, 730 - 227 * r, 800 - 84 * r
        card(c, img(key, "pressed"), x, y, w, h, a)
        v = E(u, rev + 0.45, rev + 0.95)
        card(c, img(key, "living"), 550 + 60 * (1 - v), 262, 503, 716, a * v)
        text(c, "pressed", 278, 1030, 38, SANS_SB, CREAM, a * v)
        text(c, "alive", 801, 1030, 38, SANS_SB, CREAM, a * v)
        for i, col in enumerate(cols):
            on = E(u, 0.5 + 0.25 * i, 0.9 + 0.25 * i)
            chip(
                c,
                340 + 200 * i,
                1126 + 8 * r,
                52,
                col,
                a * on * (1 - 0.75 * r * (i != right)),
                "ABC"[i],
                r * (i == right),
            )
        k = max(0, min(1, (u - 1.3) / (rev - 1.3)))
        if k < 1:
            p = skia.Paint(AntiAlias=True, Color4f=C(SOFT, a * E(u, 1.1, 1.5)))
            c.drawRect(skia.Rect.MakeXYWH(345, 1250, 390 * (1 - k), 6), p)
        credit(c, TP, "Cropped.", a)


def hue(t):
    return (math.degrees(math.atan2(t["lab"][2], t["lab"][1])) + 20) % 360


ORDER = sorted([t for t in T if t["family"] != "white"], key=hue)
ORDER += sorted([t for t in T if t["family"] == "white"], key=lambda t: -t["lab"][0])
N = len(ORDER)
R = (112, 205, 300, 448)
CX, CY = 540, 700


def seg(c, r0, r1, th, k, col, a, tip):
    if r1 <= r0 + 0.5 or a <= 0.003:
        return
    ux, uy, w0, w1 = math.cos(th), math.sin(th), k * r0, k * r1

    def f(r, w):
        return CX + ux * r - uy * w, CY + uy * r + ux * w

    p = skia.Path()
    p.moveTo(*f(r0, -w0))
    p.lineTo(*f(r1, -w1))
    if tip:
        p.quadTo(*f(r1 + w1 * 2.6, -w1), *f(r1 + w1 * 2.6, 0))
        p.quadTo(*f(r1 + w1 * 2.6, w1), *f(r1, w1))
    else:
        p.lineTo(*f(r1, w1))
    p.lineTo(*f(r0, w0))
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=C(col, a)))


def wheel(c, inner, mid, outer, a, tan=0.0, viv=0.0, won=0.0):
    """One spoke per flower: pressed color inside, the filter's guess, living color outside. inner, mid, outer grow from
    0 to 1 around the wheel; tan, viv and won dim every spoke outside that group."""
    if a <= 0.003:
        return
    k = math.pi / N * 0.93
    for i, t in enumerate(ORDER):
        th = 2 * math.pi * (i + 0.5) / N - math.pi / 2
        b = a * (1 - 0.9 * tan * (not t["tan"])) * (1 - 0.9 * viv * (not t["vivid"]))
        b *= 1 - 0.85 * won * (not t["closer"])
        for j, (key, q) in enumerate((("pressed", inner), ("guess", mid), ("living", outer))):
            r0 = R[j] + (4 if j else 0)
            g = min(max(q * 1.6 - i / N * 0.6, 0), 1)
            seg(c, r0, r0 + (R[j + 1] - r0) * g, th, k, t[key], b, j == 2)


def pairs(c, t):
    a = E(t, WH - 0.3, WH + 0.1) * (1 - E(t, DM - 0.4, DM))
    if a <= 0:
        return
    tan = E(t, TAN, TAN + 0.6) * (1 - E(t, VIV - 0.1, VIV + 0.4))
    viv = E(t, VIV - 0.1, VIV + 0.4)
    wheel(c, E(t, WH - 0.3, WH + 0.9), 0, E(t, WH + 0.7, WH + 2.3), a, tan, viv)
    words = E(t, WH, WH + 0.3) * (1 - E(t, DM - 0.4, DM - 0.05))
    first = words * (1 - E(t, TAN - 0.3, TAN))
    title(c, [f"{N} pairs, pressed and alive:", "same species, same day, same place"], first)
    legend = words * E(t, WH + 0.8, WH + 1.3)
    text(c, "Inside: pressed. Outside: alive.", 540, 1296, 36, SANS, SOFT, legend)
    text(c, "One spoke, one pair", 540, 1240, 40, SANS, CREAM, first * legend)
    b = words * E(t, TAN + 0.1, TAN + 0.5) * (1 - E(t, VIV - 0.3, VIV))
    title(c, ["Pressed tan or pale yellow?", "More often white than yellow"], b)
    text(c, "Lit: 62. Alive: 27 white, 14 yellow, 21 other", 540, 1240, 40, SANS, CREAM, b)
    b = words * E(t, VIV + 0.1, VIV + 0.5)
    title(c, ["Pressed bright yellow?", "All 24 had been yellow"], b)
    text(c, "Lit: 24", 540, 1240, 40, SANS, CREAM, b)


DEMO = [
    (BLUE, 0.0, 4.7, "Blue stars", "Closer, but too purple.", NSW),
    (LILY, 4.7, 4.7, "Scarlet river lily", "Closer, but it was red.", TP),
    (MATTED, 9.4, 4.8, "Matted pratia, a lobelia", "Too strong: it was paler.", LEON),
]


def demo(c, t):
    t -= DM
    a0 = E(t, -0.3, 0.1) * (1 - E(t, GW - DM - 0.4, GW - DM))
    if a0 <= 0 or t < -0.35:
        return
    title(
        c,
        ["Can a filter guess it? It learned", "only from other kinds of flowers"],
        a0 * E(t, 0, 0.3) * (1 - E(t, GW - DM - 0.4, GW - DM - 0.1)),
    )
    for s, b, d, name, verdict, who in DEMO:
        u = t - b
        a = a0 * E(u, -0.05, 0.3) * (1 if s == MATTED else 1 - E(u, d - 0.3, d))
        if a <= 0.003:
            continue
        g, v = E(u, 1.3, 2.2), E(u, 2.2, 2.6)
        x, y, w, h = 27, 262, 503, 716
        card(c, img(s, "pressed"), x, y, w, h, a, g, 1)
        card(c, img(s, "filter"), x, y, w, h, a, 0, g)
        card(c, img(s, "living"), 550, y, w, h, a * v)
        if 0 < g < 1:
            bar(c, x + w * g, y, h, a)
        m = x + w / 2
        text(c, "pressed", m, 1032, 38, SANS_SB, CREAM, a * (1 - E(u, 1.2, 1.5)))
        text(c, "filter’s guess", m, 1032, 38, SANS_SB, GOLD, a * E(u, 1.5, 1.8))
        text(c, "alive", 550 + w / 2, 1032, 38, SANS_SB, CREAM, a * v)
        # the untouched pressed flower stays as a small inset
        i = a * E(u, 2.0, 2.4)
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 12, y + h - 214, 150, 202), 14, 14)
        c.drawRRect(r, skia.Paint(AntiAlias=True, Color4f=C(S.PAPER, i)))
        card(c, img(s, "inset"), x + 16, y + h - 210, 142, 160, i)
        text(c, "pressed", x + 87, y + h - 23, 28, SANS_SB, CREAM, i)
        text(c, verdict, 540, 1130, 56, SERIF_I, CREAM, a * E(u, 2.5, 2.8))
        text(c, name, 540, 1196, 34, SANS, SOFT, a)
        credit(c, who, "Cropped, filter added.", a)


def finale(c, t):
    a = E(t, GW - 0.1, GW + 0.3)
    if a <= 0:
        return
    b = E(t, END, END + 0.4)
    words = E(t, GW, GW + 0.3) * (1 - E(t, END - 0.35, END))
    title(c, ["Its guess was closer than the", "pressed color for 107 of 142"], words)
    title(c, ["A hint of the living color,", "not the color itself"], b)
    wheel(c, 1, E(t, GW + 0.3, GW + 1.9), 1, a, won=E(t, GW + 2.2, GW + 2.8) * (1 - b))
    text(c, "Inside: pressed. Middle: guess. Outside: alive.", 540, 1296, 36, SANS, SOFT, words)
    text(c, "Lit: the 107. Dark: the other 35", 540, 1240, 40, SANS, CREAM, E(t, GW + 2.2, GW + 2.6) * words)
    text(c, "All pressed since 2018. Records: GBIF", 540, 1270, 36, SANS, CREAM, b)


def draw(c, t):
    quiz(c, t)
    pairs(c, t)
    demo(c, t)
    finale(c, t)


if __name__ == "__main__":
    S.write(draw, TOTAL, "day23.mp4", [float(x) for x in sys.argv[1:]] or None)
