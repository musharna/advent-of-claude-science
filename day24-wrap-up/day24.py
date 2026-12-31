"""Day 24 video: an advent calendar of the 23 days before it, with six doors opened again.
In: doors/NN.png, clips/NN.mp4, photos/. Run: python day24.py [t ...]   (with times in seconds, saves those frames)"""

import functools
import math
import os
import subprocess
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S
from style import SANS, SANS_SB, SERIF_I, C, E

W, H = S.W, S.H
S.PAPER = NIGHT = (16, 25, 45)
CREAM, SOFT, STAR = (244, 238, 224), (164, 175, 196), (246, 206, 120)
DOOR = [(39, 92, 72), (158, 44, 50), (28, 68, 84)]
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
IMG = {k: skia.Image.open(os.path.join(HERE, "doors", f"{k:02d}.png")) for k in range(1, 24)}
TREE = skia.Image.open(os.path.join(HERE, "photos", "tree.png"))
PAIR = skia.Image.open(os.path.join(HERE, "photos", "flowers.png"))
CW, CH, GAP, X0, Y0 = 236, 166, 12, 50, 158
# day, size of the picture, middle of the picture, question, note under the picture, answer, credit
FEATURES = [
    (
        4,
        (980, 664),
        640,
        "How tall is a tree, from one photo?",
        "",
        ["The AI ranks trees well by height, but it", "is typically off by 25 to 33%"],
        "First photo: Mollyyyyanders, CC BY-SA 4.0, tinted",
    ),
    (
        6,
        (770, 770),
        655,
        "Does an AI fall for a bee orchid?",
        "",
        ["One model saw an “insect” in 49% of them,", "and in 12% of other orchids"],
        "Photos: Elias; Ole N., iNaturalist, CC BY, outlines added",
    ),
    (
        12,
        (980, 544),
        620,
        "What is in a vanilla pod’s RNA?",
        "One square = one RNA sequence",
        ["In this pod, 70% of the RNA sequences", "came from one virus"],
        "",
    ),
    (
        14,
        (980, 771),
        625,
        "Do orchid labels match the DNA?",
        "One star = one Dendrobium sample, pink = mismatch",
        ["Mostly, but at least 24 of 1,753 samples", "carry another species’ chloroplast DNA"],
        "",
    ),
    (
        21,
        (880, 664),
        556,
        "What is different in a white flower?",
        "",
        ["In 9 of 19 species, white flowers had at least", "4 times less RNA for a pigment gene"],
        "Photos: Chris Lindorff; Peter Crowcroft, iNaturalist, CC BY",
    ),
    (
        22,
        (980, 830),
        645,
        "Can a pressed plant stand up again?",
        "",
        ["Picked in 1933, rebuilt from its outline.", "Colors, roots, flower shape, leaf angles: guesses"],
        "",
    ),
]
OPEN, STEP = -0.95, 0.14
FIRST = 4.2
STARTS = [FIRST + s for s in (0, 6, 12, 18, 24, 31, 37.6)]
BACK = STARTS[-1] + 0.5
LAST = BACK + 4.6
TOTAL = LAST + 5.0
CREDITS = [
    "Photos, cropped, some marked or tinted. CC BY: Justin Ponder, Ole N., Marilynn Miller,",
    "Lek Khauv, Wendy McCrady, Pauline Carmel Joy Eje, Piotr Lukasik, Lisa Bennett,",
    "Chris Lindorff, Peter Crowcroft, blumenbiene, Motohiro Sunouchi. CC BY-SA:",
    "Lasse Ylianttila, Mollyyyyanders. CC0: Jean-Paul Boerekamps. By day: see the repository",
]
rng = np.random.default_rng(24)
SNOW = [
    (
        rng.uniform(0, W),
        rng.uniform(0, H),
        rng.uniform(1.2, 3.2),
        rng.uniform(18, 46),
        rng.uniform(0, 6.3),
    )
    for _ in range(70)
]


def text(c, s, x, y, size, tf=SANS, col=CREAM, a=1.0, align="center"):
    return S.text(c, s, x, y, size, tf, col, a, align)


def rounded(x, y, w, h, r=14):
    return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)


def cell(k):
    return X0 + ((k - 1) % 4) * (CW + GAP), Y0 + ((k - 1) // 4) * (CH + GAP), CW, CH


def picture(c, im, box, a, r=14, zoom=1.0):
    """The picture, cropped to fill the box."""
    if a <= 0.003:
        return
    x, y, w, h = box
    s = max(w / im.width(), h / im.height()) * zoom
    iw, ih = im.width() * s, im.height() * s
    c.save()
    c.clipRRect(rounded(x, y, w, h, r), skia.ClipOp.kIntersect, True)
    at = skia.Rect.MakeXYWH(x + (w - iw) / 2, y + (h - ih) / 2, iw, ih)
    c.drawImageRect(im, at, SMOOTH, skia.Paint(AntiAlias=True, Alphaf=a))
    c.restore()


def star(c, x, y, r, a, turn=0.0):
    p = skia.Path()
    for i in range(16):
        q = math.radians(i * 22.5 - 90) + turn
        k = r * (1 if i % 4 == 0 else 0.62 if i % 2 == 0 else 0.26)
        (p.moveTo if i == 0 else p.lineTo)(x + k * math.cos(q), y + k * math.sin(q))
    p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=C(STAR, a)))


def door(c, k, g, a):
    """A door swinging open on its left edge; g = 0 closed, 1 open."""
    if g >= 1 or a <= 0.003:
        return
    x, y, w, h = cell(k)
    f, skew = math.cos(g * math.pi / 2), 16 * math.sin(g * math.pi / 2)
    col = tuple(v * (1 - 0.45 * g) for v in DOOR[(k + (k - 1) // 4) % 3])
    p = skia.Path()
    p.moveTo(x, y)
    p.lineTo(x + w * f, y - skew)
    p.lineTo(x + w * f, y + h + skew)
    p.lineTo(x, y + h)
    p.close()
    c.drawPath(
        p,
        skia.Paint(AntiAlias=True, Color4f=C(col, a), PathEffect=skia.CornerPathEffect.Make(14)),
    )
    if f > 0.12:
        c.save()
        c.translate(x + w * f / 2, y + h / 2 + 22)
        c.scale(f, 1)
        text(c, str(k), 0, 0, 64, SERIF_I, CREAM, a)
        c.restore()


def grid(c, t):
    a = 1 - E(t, FIRST, FIRST + 0.6) + E(t, BACK - 0.4, BACK + 0.2) * (1 - E(t, LAST, LAST + 0.6))
    for t1 in STARTS[1:-1]:
        a += 0.5 * E(t, t1 - 0.1, t1 + 0.2) * (1 - E(t, t1 + 0.3, t1 + 0.7))
    if a <= 0.003:
        return
    for k in range(1, 25):
        box = cell(k)
        t0 = OPEN + STEP * (k - 1) if k < 24 else BACK + 0.9
        g = E(t, t0, t0 + 0.8)
        if g > 0 and k < 24:
            picture(c, IMG[k], box, a)
            tag = rounded(box[0] + 8, box[1] + 8, 46 if k > 9 else 34, 34, 9)
            c.drawRRect(tag, skia.Paint(AntiAlias=True, Color4f=C(NIGHT, 0.82 * a)))
            text(
                c,
                str(k),
                box[0] + 8 + (23 if k > 9 else 17),
                box[1] + 33,
                23,
                SANS_SB,
                CREAM,
                a,
            )
        elif g > 0:
            c.drawRRect(rounded(*box), skia.Paint(AntiAlias=True, Color4f=C((36, 50, 84), a)))
            star(c, box[0] + CW / 2, box[1] + CH / 2, 62, a * (t < LAST))
        door(c, k, g, a)
    for i, line in enumerate(CREDITS):
        text(c, line, 540, 1250 + 26 * i, 21, SANS, SOFT, a * E(t, 0.1, 0.6))
    v = 1 - E(t, FIRST - 0.2, FIRST + 0.2)
    text(c, "24 days of small science", 540, 78, 68, SERIF_I, CREAM, v)
    text(c, "Advent of Claude Science: the last door", 540, 132, 36, SANS, CREAM, v)
    v = E(t, BACK, BACK + 0.4) * (1 - E(t, LAST - 0.1, LAST + 0.3))
    text(c, "Which door was your favorite?", 540, 104, 68, SERIF_I, CREAM, v)


@functools.lru_cache(maxsize=8)
def frame(day, i):
    return skia.Image.open(os.path.join(HERE, "clips", f"{day:02d}", f"{i:03d}.jpg"))


@functools.cache
def length(day):
    return len(os.listdir(os.path.join(HERE, "clips", f"{day:02d}")))


@functools.lru_cache(maxsize=2)
def pair_half(left):
    return PAIR.makeSubset(skia.IRect.MakeXYWH(left, 0, 536, 810))


def scene(c, day, box, u):
    """What is behind the big door."""
    x, y, w, h = box
    im = None if day == 21 else frame(day, min(max(int(u * 30), 0), length(day) - 1) + 1)
    if day == 4:
        cut = E(u, 1.5, 1.9)
        i = min(max(int((u - 1.5) * 30), 0), length(day) - 1) + 1
        picture(c, frame(day, i), box, 1, 22)
        k = w / 1200
        c.drawRect(
            skia.Rect.MakeXYWH(x + 24 * k, y + h - 76 * k, 640 * k, 60 * k), skia.Paint(Color4f=C((250, 251, 246)))
        )
        for left, col, label in ((40, (31, 34, 30), "laser scan"), (330, (200, 98, 40), "from one photo")):
            c.drawRect(skia.Rect.MakeXYWH(x + left * k, y + h - 52 * k, 36 * k, 10 * k), skia.Paint(Color4f=C(col)))
            text(c, label, x + (left + 48) * k, y + h - 34 * k, 40 * k, SANS_SB, col, 1, "left")
        picture(c, TREE, box, 1 - cut, 22)
    elif day == 21:
        half = (w - 8) / 2
        for side, left in ((0, x), (544, x + half + 8)):
            picture(c, pair_half(side), (left, y, half, h), 1, 22)
    elif day == 22:
        c.drawRRect(rounded(*box, 22), skia.Paint(AntiAlias=True, Color4f=C((236, 229, 213))))
        s = h / im.height()
        c.save()
        c.clipRRect(rounded(*box, 22), skia.ClipOp.kIntersect, True)
        at = skia.Rect.MakeXYWH(x + w / 2 - 0.6 * im.width() * s, y, im.width() * s, h)
        c.drawImageRect(im, at, SMOOTH, skia.Paint(AntiAlias=True))
        c.restore()
    else:
        picture(c, im, box, 1, 22)
    if day == 12:
        k = w / 1200
        c.drawRect(skia.Rect.MakeXYWH(x + 168 * k, y + 262 * k, 865 * k, 71 * k), skia.Paint(Color4f=C((43, 75, 54))))
        text(c, "Does it match a virus?", x + w / 2, y + 313 * k, 44 * k, SANS_SB)


def bars(c, t, a):
    """RNA of the pigment gene DFR in the two color forms of this orchid (log2 difference -4.0)."""
    text(c, "RNA of the pigment gene DFR in this orchid", 540, 932, 32, SANS, SOFT, a)
    grow = E(t, 0.0, 0.9)
    for y, name, share, col in ((956, "white", 1 / 16, (238, 238, 234)), (1012, "purple", 1, (158, 92, 226))):
        text(c, name, 236, y + 31, 34, SANS_SB, CREAM, a, "right")
        c.drawRRect(rounded(256, y, max(660 * share * grow, 4), 40, 4), skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    text(c, "16 times less", 256 + 660 / 16 + 20, 987, 32, SANS_SB, CREAM, a * grow, "left")


def features(c, t):
    for i, (day, (w, h), mid, question, note, answer, credit) in enumerate(FEATURES):
        t0, t1 = STARTS[i], STARTS[i + 1]
        if not t0 < t < t1 + 0.5:
            continue
        grow, gone = E(t, t0, t0 + 0.7), E(t, t1, t1 + 0.4)
        a = E(t, t0, t0 + 0.3) * (1 - gone)
        big = (540 - w / 2, mid - h / 2, w, h)
        box = [p + (q - p) * grow for p, q in zip(cell(day), big)]
        c.saveLayer(None, skia.Paint(Alphaf=a))
        scene(c, day, box, t - t0 - 0.45)
        c.restore()
        words = 1 - E(t, t1 - 0.25, t1 + 0.05)
        v = E(t, t0 + 0.5, t0 + 0.8) * words
        text(c, f"Day {day}", 540, 96, 36, SANS_SB, STAR, v)
        text(c, question, 540, 186, 66, SERIF_I, CREAM, v)
        text(c, note, 540, mid + h / 2 + 50, 32, SANS, SOFT, v)
        if day == 21:
            bars(c, t - t0 - 1.0, E(t, t0 + 0.7, t0 + 1.0) * words)
        v = E(t, t0 + 0.8, t0 + 1.2) * words
        size = min([44] + [44 * 1000 / S.font(SANS_SB, 44).measureText(s) for s in answer])
        text(c, answer[0], 540, 1150, size, SANS_SB, CREAM, v)
        text(c, answer[1], 540, 1208, size, SANS_SB, CREAM, v)
        text(c, credit, 540, 1310, 25, SANS, SOFT, v)


def close(c, t):
    if t < LAST:
        return
    u = E(t, LAST, LAST + 1.1)
    x, y, w, h = cell(24)
    x, y = x + w / 2, y + h / 2
    star(
        c,
        x + (540 - x) * u,
        y + (330 - y) * u,
        62 + 88 * u,
        1,
        0.25 * math.sin(0.5 * (t - LAST)) * u,
    )
    v = E(t, LAST + 0.8, LAST + 1.3)
    text(c, "Thanks for", 540, 620, 96, SERIF_I, CREAM, v)
    text(c, "following along", 540, 724, 96, SERIF_I, CREAM, v)
    v = E(t, LAST + 1.2, LAST + 1.7)
    text(c, "Code, data and corrections:", 540, 880, 38, SANS, SOFT, v)
    text(
        c,
        "github.com/musharna/advent-of-claude-science",
        540,
        938,
        40,
        SANS_SB,
        STAR,
        v,
    )
    v = E(t, LAST + 1.6, LAST + 2.1)
    text(c, "16 headlines got a second check on Day 18:", 540, 1070, 34, SANS, SOFT, v)
    text(c, "6 held, 8 got weaker, 2 fell", 540, 1116, 34, SANS, SOFT, v)
    text(c, "Made with Claude Code", 540, 1290, 34, SANS, SOFT, v)


def clear(y, t):
    """How much of a snow dot shows at height y: none behind text."""
    if FIRST - 0.2 < t < BACK - 0.2:
        bands = [(0, 225), (900, 1350)]
    elif t > LAST:
        bands = [(530, 1310)]
    else:
        bands = [(0, 158), (1214, 1350)]
    return min(min(max(max(a - y, y - b) / 30, 0), 1) for a, b in bands)


def draw(c, t):
    for x, y, r, v, p in SNOW:
        q = (y + v * t) % H
        S.dot(c, (x + 14 * math.sin(0.6 * t + p)) % W, q, r, CREAM, 0.3 * clear(q, t))
    grid(c, t)
    features(c, t)
    close(c, t)


def unpack(day):
    """clips/NN.mp4 -> clips/NN/001.jpg, ..."""
    folder = os.path.join(HERE, "clips", f"{day:02d}")
    if not os.path.isdir(folder):
        os.makedirs(folder)
        cmd = ["ffmpeg", "-loglevel", "error", "-i", folder + ".mp4", "-q:v", "2", os.path.join(folder, "%03d.jpg")]
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    for day in (4, 6, 12, 14, 22):
        unpack(day)
    S.write(draw, TOTAL, "day24.mp4", [float(x) for x in sys.argv[1:]] or None)
