"""Day 22 video: a wildflower pressed in 1933 goes from folded outline to standing 3D plant, with the guesses marked.
In: pieces/, ../anim/frames/ (render.sh), and KHD00040086.JPG, the sheet photo (link in the README).
Run: python day22.py [t ...]   (with times in seconds, saves those frames to stills/ instead)"""

import contextlib
import functools
import json
import math
import os
import sys

import numpy as np
import skia
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(os.path.dirname(HERE), "anim")
sys.path[:0] = [HERE, ANIM]
import style as S  # noqa: E402
import timeline as TL  # noqa: E402
from style import SANS, SANS_SB, SERIF_I, E  # noqa: E402

W, H = S.W, S.H
PAPER, SHEET, INK, SOFT, GREEN, GUESS = (
    (236, 229, 213),
    (250, 247, 238),
    (31, 34, 30),
    (104, 100, 90),
    (52, 96, 40),
    (128, 125, 118),
)
SHIFT = 4.4  # video time = 3D time + SHIFT
HOOK = 1.9  # the finished plant, before the sheet
FOLD0, FOLD1 = 6.2, 9.2  # unfolding
STAND = 12.6  # "I stood it back up"
END = TL.T["end"] + SHIFT
TOTAL = END + 11.5
BODY, LEAD = 44, 56
MV = json.load(open(os.path.join(HERE, "pieces", "moves.json")))
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
K0 = MV["mm_a"] * TL.PX_MM  # photo-frame pixels -> screen
SHEET_C = np.mean(MV["sheet"], 0)
SHEET_AT = np.array([726.0, 742.0])
GA = [1.0]


@contextlib.contextmanager
def fade(a):
    old = GA[0]
    GA[0] = old * max(0.0, min(1.0, a))
    try:
        yield
    finally:
        GA[0] = old


def text(c, s, x, y, size, tf=SANS, col=INK, a=1.0, align="left"):
    return S.text(c, s, x, y, size, tf, col, a * GA[0], align)


def para(c, lines, x, y, size, tf=SANS_SB, col=INK, lead=1.28, align="left"):
    for i, s in enumerate(lines):
        text(c, s, x, y + i * size * lead, size, tf, col, 1.0, align)


def title(c, lines, y=112, size=62, x=60):
    para(c, lines, x, y, size, SERIF_I, INK, 1.16)


def io(t, a, b, d=0.45):
    return E(t, a, a + d) * (1 - E(t, b - d, b))


@functools.lru_cache(None)
def piece(name):
    return skia.Image.open(os.path.join(HERE, "pieces", name + ".png")).withDefaultMipmaps()


def tint(col, a=1.0):
    p = skia.Paint(AntiAlias=True, Alphaf=a * GA[0])
    p.setColorFilter(skia.ColorFilters.Blend(skia.Color(*col), skia.BlendMode.kSrcIn))
    return p


def draw_piece(c, name, M, col=INK, a=1.0):
    """M: 3x3 from photo-frame (or hand-outline) pixels to the screen."""
    cx, cy = MV["pieces"][name]["corner"] if name != "hand" else MV["hand_corner"]
    u = MV["up"]
    m = np.asarray(M) @ np.array([[1 / u, 0, cx], [0, 1 / u, cy], [0, 0, 1]])
    c.save()
    c.concat(skia.Matrix.MakeAll(*[float(v) for v in m.ravel()]))
    c.drawImage(piece(name), 0, 0, SMOOTH, tint(col, a))
    c.restore()


def sim(scale, ang, src, dst):
    """Similarity that turns by ang (rad), scales, and carries src onto dst."""
    ca, sa = scale * math.cos(ang), scale * math.sin(ang)
    R = np.array([[ca, -sa], [sa, ca]])
    t = np.asarray(dst) - R @ np.asarray(src)
    return np.array([[ca, -sa, t[0]], [sa, ca, t[1]], [0, 0, 1]])


def flat(mm):
    """mm on the hand outline (x right, y down from the crown) -> screen."""
    return np.array([TL.CX, TL.BASE_Y]) + np.asarray(mm, float) * TL.PX_MM


def moves(u):
    """Screen matrices of the three pieces at unfolding progress u."""
    F = np.array(MV["fold"])
    f0 = SHEET_AT + K0 * (F - SHEET_C)
    side = np.array([-45.0, 0.0]) * math.sin(math.pi * u)  # keeps the roots inside the frame as they swing
    G = np.array(MV["pieces"]["high"]["end"])
    f1 = flat((G @ [*F, 1.0])[:2])
    d0, d1 = (
        np.array(MV["root"]) - F,
        flat(MV["root_to"]) - f1,
    )  # the root clump lands on the one in the hand outline
    end = dict(
        high=(math.hypot(G[0, 0], G[1, 0]) * TL.PX_MM, math.atan2(G[1, 0], G[0, 0])),
        low=(
            np.hypot(*d1) / np.hypot(*d0),
            (math.atan2(d1[1], d1[0]) - math.atan2(d0[1], d0[0])) % (2 * math.pi),
        ),
    )
    out = {}
    for name, (k1, ang) in end.items():
        out[name] = sim(TL.mix(K0, k1, u), ang * u, F, f0 + (f1 - f0) * u + side)
    q = MV["pieces"]["leaf"]
    C = np.array(q["center"])
    a, b = SHEET_AT + K0 * (C - SHEET_C), flat(q["to"])
    v = u * u * (3 - 2 * u)
    lift = np.array([-120.0, 0.0]) * math.sin(math.pi * v * v)  # keeps it left of the stem
    out["leaf"] = sim(K0, math.radians(q["turn"]) * v, C, a + (b - a) * v + lift)
    return out


HAND = sim(MV["mm_h"] * TL.PX_MM, 0.0, MV["crown"], (TL.CX, TL.BASE_Y))


def hand_at(c, x, y, px_mm, col=INK, a=1.0):
    draw_piece(c, "hand", sim(MV["mm_h"] * px_mm, 0.0, MV["crown"], (x, y)), col, a)


def sheet(c):
    pts = [SHEET_AT + K0 * (np.array(p) - SHEET_C) for p in MV["sheet"]]
    p = skia.Path()
    p.moveTo(*map(float, pts[0]))
    for q in pts[1:]:
        p.lineTo(*map(float, q))
    p.close()
    sh = skia.Paint(
        AntiAlias=True,
        Color4f=S.C((90, 78, 55), 0.35),
        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9),
    )
    c.save()
    c.translate(0, 5)
    c.drawPath(p, sh)
    c.restore()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=S.C(SHEET, 1.0)))
    return p


@functools.lru_cache(None)
def photo():
    im = Image.open(os.path.join(HERE, "KHD00040086.JPG")).convert("RGBA")
    k = 1800 / im.width
    im = im.resize((1800, round(im.height * k)), Image.LANCZOS)
    return S.sk(np.asarray(im)).withDefaultMipmaps()


def frame3d(kind, t3):
    f = round(t3 * TL.FPS)
    return skia.Image.open(os.path.join(ANIM, "frames", kind, f"{f:05d}.png"))


def plant(c, kind, t3, a):
    if a <= 0.002:
        return
    c.drawImageRect(
        frame3d(kind, t3), skia.Rect.MakeWH(W, H), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=a * GA[0])
    )


def bullet(c, x, y, s, size=36, col=INK, mark=GREEN):
    S.dot(c, x + 7, y - size * 0.33, 6.5, mark, GA[0])
    text(c, s, x + 30, y, size, SANS, col)


# ------------------------------------------------------------------ scenes
def s_open(c, t):
    with fade(1 - E(t, FOLD0 - 0.1, FOLD0 + 0.5)):
        title(c, ["How much of a living plant is", "left in its pressed outline?"], 116, 68)
    plant(c, "color", TL.T["press"] + 4.1 + t, 1 - E(t, HOOK - 0.3, HOOK + 0.1))
    a = E(t, HOOK - 0.3, HOOK + 0.1) * (1 - E(t, FOLD0 - 0.1, FOLD0 + 0.6))
    if a <= 0:
        return
    with fade(a):
        para(c, ["Great blue", "lobelia,", "Indiana, 1933"], 60, 470, BODY)
    c.saveLayerAlpha(None, round(255 * a))  # sheet, shadow and photo fade as one
    path = sheet(c)
    see = 1 - E(t, 4.3, 5.3)
    if see > 0:
        c.save()
        c.clipPath(path, skia.ClipOp.kIntersect, True)
        k = K0 / 2.0
        o = SHEET_AT - K0 * SHEET_C
        c.drawImageRect(
            photo(),
            skia.Rect.MakeXYWH(float(o[0]), float(o[1]), photo().width() * k, photo().height() * k),
            SMOOTH,
            skia.Paint(AntiAlias=True, Alphaf=see),
        )
        c.restore()
        text(c, "Photo: Denver Botanic Gardens, CC0", 60, 1290, 30, SANS, SOFT, see)
    c.restore()


def s_outline(c, t):
    u = E(t, FOLD0, FOLD1)
    on = E(t, 4.0, 5.0)
    swap = E(t, FOLD1 - 0.1, FOLD1 + 0.7)
    gone = 1 - E(t, SHIFT + 8.7, SHIFT + 9.25)
    if swap < 1 and on > 0:
        M = moves(u)
        a = on * (1.0 if swap < 0.5 else 2 - 2 * swap)
        c.saveLayerAlpha(None, round(255 * a))
        for n in ("low", "high", "leaf"):
            draw_piece(c, n, M[n])
        for n in ("low", "high"):  # the joint at the fold
            (x0, y0), (x1, y1) = [(M[n] @ [*q, 1.0])[:2] for q in (MV["fold"], MV["pieces"][n]["joint"])]
            c.drawLine(
                float(x0),
                float(y0),
                float(x1),
                float(y1),
                skia.Paint(
                    AntiAlias=True, Color4f=S.C(INK, 1.0), StrokeWidth=9, StrokeCap=skia.Paint.kRound_Cap
                ),
            )
        c.restore()
    if gone > 0 and swap > 0:
        draw_piece(c, "hand", HAND, INK, min(1.0, 2 * swap) * gone)
    with fade(io(t, FOLD0 + 0.5, STAND + 0.1)):
        para(
            c, ["I unfolded its", "outline by hand", "and put one loose", "leaf back by eye."], 60, 470, BODY
        )


def s_plant(c, t):
    t3 = t - SHIFT
    g = TL.gray(t3)
    out = 1 - E(t3, TL.T["quad"] - 0.1, TL.T["quad"] + 0.4)
    if TL.R0 <= t3 <= TL.G1:
        if g < 1:
            plant(c, "color", t3, E(t3, 8.2, 9.1) * out)
        if g > 0:
            plant(c, "marked", t3, g * out)
    with fade(io(t, STAND + 0.1, SHIFT + TL.T["press"] + 5.4)):
        para(c, ["Using only this", "outline, not the", "photo, I stood it", "back up in 3D."], 60, 470, BODY)
    a = SHIFT + TL.T["gray"]
    with fade(io(t, a, SHIFT + TL.T["quad"] + 0.2)):
        for y, col, s in ((470, INK, "From the outline"), (470 + LEAD + 6, GUESS, "Guessed shape")):
            S.dot(c, 74, y - 15, 13, col, GA[0])
            text(c, s, 104, y, BODY, SANS_SB)
        with fade(E(t, a + 0.7, a + 1.1)):
            para(c, ["All colors and", "leaf tilts are", "guesses too."], 60, 670, BODY)


def s_quad(c, t):
    t3 = t - SHIFT
    a = TL.T["quad"] + 0.2
    if t3 < a or t > END + 0.6:
        return
    with fade((1 - E(t, END, END + 0.5)) * E(t3, a, a + 0.5)):
        plant(c, "quad", min(t3, TL.Q1), 1.0)
        title(c, ["Which way did each leaf point?"], 116, 68)
        para(c, ["The outline only shows left or right."], 60, 196, BODY, SANS)
        with fade(io(t3, a + 1.8, TL.T["flatten"] + 0.5, 0.4)):
            para(c, ["Here are four guesses."], 60, 196 + LEAD, BODY, SANS)
        with fade(E(t3, TL.T["flatten"] + 0.5, TL.T["flatten"] + 0.9)):
            para(c, ["Pressed flat, all four look the same."], 60, 196 + LEAD, BODY, SANS)


def s_end(c, t):
    with fade(E(t, END + 0.4, END + 0.9)):
        title(c, ["What the outline kept,", "and what it lost"], 116, 68)
        hand_at(c, 220, 1085, 1.42)
        for y, head, items, col in (
            (400, "Kept", ("stem length", "most leaf shapes", "rough flower positions"), INK),
            (
                700,
                "Lost",
                ("color", "flower and root detail", "hidden leaves", "leaf tilt and direction"),
                GUESS,
            ),
        ):
            text(c, head, 440, y, 52, SANS_SB)
            for i, s in enumerate(items):
                bullet(c, 440, y + 68 + i * LEAD, s, 42, INK, col)
        text(c, "Specimen KHD00040086, Denver Botanic Gardens", 60, 1212, 30, SANS, SOFT)
        text(c, "Code: github.com/musharna/advent-of-claude-science", 60, 1254, 30, SANS, SOFT)
        text(c, "Advent of Claude Science · Day 22", 60, 1296, 30, SANS_SB, SOFT)


def draw(c, t):
    GA[0] = 1.0
    if t < FOLD0 + 0.7:
        s_open(c, t)
    if HOOK - 0.3 < t < SHIFT + 9.3:
        s_outline(c, t)
    if t > STAND - 0.1:
        s_plant(c, t)
        s_quad(c, t)
    if t > END + 0.3:
        s_end(c, t)


if __name__ == "__main__":
    S.HERE, S.PAPER = HERE, PAPER
    stills = [float(a) for a in sys.argv[1:]]
    S.write(draw, TOTAL, "day22.mp4", stills or None)
