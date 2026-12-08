"""Animation: a BioCLIP 2 "white direction" learned from squirrels, read on birds; then the black-squirrel direction.
Inputs: data/{scores,chosen,bbox,credits}.json, albino-pilot embeddings. Output: coats.mp4 (silent, 1080x1350, 30 fps).
Usage: ~/advent-work/.venv-video/bin/python coats.py [t1 t2 ...]   (times -> still PNGs instead of the video)"""

import json
import multiprocessing as mp
import signal
import subprocess
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)

import numpy as np
import skia
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1350, 30
PILOT = "/home/mjarnold/advent-work/albino-pilot/"
FONTS = "/home/mjarnold/advent-work/day08-id/fonts/"
BG, INK, DIM = (9, 11, 19), (238, 240, 246), (178, 186, 204)
GOLD, GOLD_PT = (255, 206, 138), (255, 176, 72)
GRAY_PT = (120, 136, 178)
VIOLET = (176, 140, 255)
SERIF_I = skia.Typeface.MakeFromFile(FONTS + "Fraunces-Italic-Title.ttf")
SANS = skia.Typeface.MakeFromFile(FONTS + "Inter-Regular.ttf")
SANS_SB = skia.Typeface.MakeFromFile(FONTS + "Inter-SemiBold.ttf")
SANS_B = skia.Typeface.MakeFromFile(FONTS + "Inter-Display-Bold.ttf")

# timeline (s)
T1, SORT0, SORT1, ARR, T2, T3, T4, T_END = 3.2, 5.6, 7.4, 7.8, 12.0, 22.5, 32.5, 37.0


def E(t, a, b):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(a, b, u):
    return a + (b - a) * u


def C(rgb, a=1.0):
    return skia.Color4f(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, max(0.0, min(1.0, a)))


def font(tf, size):
    f = skia.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
    return f


def text(c, s, x, y, size, tf, col, a, align="left"):
    if a <= 0.003:
        return
    f = font(tf, size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    c.drawString(
        s,
        x0,
        y + 8 * (1 - min(1, a)) ** 2,
        f,
        skia.Paint(AntiAlias=True, Color4f=C(col, a)),
    )


def tracked(c, s, x, y, size, tf, col, a, track=0.16):
    if a <= 0.003:
        return
    f = font(tf, size)
    ws = [f.measureText(ch) for ch in s]
    xx = x - (sum(ws) + track * size * (len(s) - 1)) / 2
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a))
    for ch, w in zip(s, ws):
        c.drawString(ch, xx, y, f, p)
        xx += w + track * size


def glow(c, x, y, r, col, a, blur):
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a), BlendMode=skia.BlendMode.kPlus)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    c.drawCircle(x, y, r, p)


# ---------- data
S = json.load(open("data/scores.json"))
CH = json.load(open("data/chosen.json"))
BOX = json.load(open("data/bbox.json"))
CRED = json.load(open("data/credits.json"))
SP = [
    ("Sciurus carolinensis", "Gray squirrel"),
    ("Turdus migratorius", "American robin"),
    ("Buteo jamaicensis", "Red-tailed hawk"),
    ("Passer domesticus", "House sparrow"),
    ("Corvus brachyrhynchos", "American crow"),
]
SPI = {s: i for i, (s, _) in enumerate(SP)}


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(
        ((pos[:, None] > neg[None]) + 0.5 * (pos[:, None] == neg[None])).mean()
    )


PCT = {}
for s, _ in SP:
    PCT[s] = round(
        100
        * auc(
            [r["wc"] for r in S if r["species"] == s and r["set"] == "white"],
            [r["wc"] for r in S if r["species"] == s and r["set"] == "normal"],
        )
    )
SQ_N = [r for r in S if r["species"] == SP[0][0] and r["set"] == "normal"]
B_PCT = round(
    100 * auc([r["bc"] for r in S if r["set"] == "melanistic"], [r["bc"] for r in SQ_N])
)


# b and w for every chosen photo (project photos were scored on w only in scores.json)
def emb_lookup():
    out = {}
    for npz in ("data/emb.npz", "data/emb_b.npz"):
        Z = np.load(PILOT + npz)
        for p, e in zip(Z["photo_id"], Z["emb"]):
            out[int(p)] = e
    return out


EMB = emb_lookup()
w_dir, b_dir = np.load(PILOT + "data/w.npy"), np.load(PILOT + "data/b.npy")
MED_B = np.median([r["b"] for r in SQ_N])
for k, x in CH.items():
    e = EMB[x["photo_id"]]
    x["bc"] = float(e @ b_dir) - MED_B if x["species"] == SP[0][0] else 0.0

# dots: every test photo; x from centered white score, jitter fixed per dot
lo, hi = np.percentile([r["wc"] for r in S], [0.5, 99.5])
X0, X1 = 120.0, 960.0


def XS(v):
    return X0 + (min(max(v, lo), hi) - lo) / (hi - lo) * (X1 - X0)


rng = np.random.default_rng(5)
DOTS = []
for r in S:
    if r["set"] == "melanistic":
        continue
    DOTS.append(
        dict(
            sp=SPI[r["species"]],
            white=r["set"] == "white",
            x=XS(r["wc"]),
            wc=r["wc"],
            bc=r["bc"],
            j=float(rng.uniform(-1, 1)),
            cx=float(rng.normal(0, 1)),
            cy=float(rng.normal(0, 1)),
            ph=float(rng.uniform(0, 6.28)),
        )
    )
BLACK = [
    dict(
        wc=r["wc"],
        bc=r["bc"],
        j=float(rng.uniform(-1, 1)),
        ph=float(rng.uniform(0, 6.28)),
    )
    for r in S
    if r["set"] == "melanistic"
]


# tiles
def crop_tile(x, box, px=256):
    im = Image.open(PILOT + x["img"]).convert("RGB")
    x0, y0, x1, y1 = box
    side = max(x1 - x0, y1 - y0) * 1.3
    side = min(side, im.size[0], im.size[1])
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    l = min(max(cx - side / 2, 0), im.size[0] - side)
    t = min(max(cy - side / 2, 0), im.size[1] - side)
    a = np.asarray(
        im.crop((int(l), int(t), int(l + side), int(t + side))).resize(
            (px, px), Image.LANCZOS
        )
    )
    rgba = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    return skia.Image.fromarray(
        np.ascontiguousarray(rgba), colorType=skia.kRGBA_8888_ColorType
    )


TILES = {}
for k, x in CH.items():
    sp, kind = k.split("@")[0].split("/")
    TILES[k] = dict(
        img=crop_tile(x, BOX[k]),
        sp=SPI[x["species"]],
        kind=kind,
        wc=x["wc"],
        bc=x["bc"],
    )
ROW_TILES = {}
for k, tl in TILES.items():
    if tl["kind"] != "black":
        ROW_TILES.setdefault(tl["sp"], []).append(k)
for i in ROW_TILES:
    ROW_TILES[i].sort(key=lambda k: TILES[k]["wc"])


def draw_tile(c, k, cx, cy, size, a):
    if a <= 0.003:
        return
    tl = TILES[k]
    col = {"white": GOLD_PT, "normal": GRAY_PT, "black": VIOLET}[tl["kind"]]
    r = skia.RRect.MakeRectXY(
        skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size),
        size * 0.14,
        size * 0.14,
    )
    sh = skia.Paint(AntiAlias=True, Color4f=C((0, 0, 0), 0.55 * a))
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
    c.drawRRect(r, sh)
    c.save()
    c.clipRRect(r, skia.ClipOp.kIntersect, True)
    p = skia.Paint(AntiAlias=True, Alphaf=a)
    c.drawImageRect(
        tl["img"],
        skia.Rect.MakeXYWH(cx - size / 2, cy - size / 2, size, size),
        skia.SamplingOptions(skia.CubicResampler.Mitchell()),
        p,
    )
    c.restore()
    c.drawRRect(
        r,
        skia.Paint(
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=2.5,
            Color4f=C(col, 0.95 * a),
        ),
    )


def dot(c, x, y, white, a, r=4.2, col=None):
    col = col or (GOLD_PT if white else GRAY_PT)
    if white:
        glow(c, x, y, r * 2.2, col, 0.22 * a, 6)
    c.drawCircle(
        x,
        y,
        r,
        skia.Paint(AntiAlias=True, Color4f=C(col, (0.95 if white else 0.7) * a)),
    )


# ---------- layout per scene
def row_geom(i, u_rows):
    """Squirrel row is big in scene 1 (u_rows=0) and shrinks to row 0 of five (u_rows=1)."""
    big = dict(label_y=320, tile_y=500, tile=152, track_y=840, jit=46, pct_y=324)
    y0 = 300 + i * 206
    small = dict(
        label_y=y0 + 20,
        tile_y=y0 + 82,
        tile=104,
        track_y=y0 + 168,
        jit=13,
        pct_y=y0 + 24,
    )
    if i > 0:
        return small
    return {k: lerp(big[k], small[k], u_rows) for k in big}


def tile_xs(n, u_rows):
    span = lerp(860, 860, u_rows)
    return (
        [W / 2 - span / 2 + j * span / (n - 1) for j in range(n)] if n > 1 else [W / 2]
    )


def plane_xy(wc, bc):
    """Scene 3 plane: x = white direction, y = black direction (up)."""
    x = XS(wc)
    blo, bhi = -0.12, 0.31
    y = 1170 - (min(max(bc, blo), bhi) - blo) / (bhi - blo) * 640
    return x, y


def header(c, t, a, l1, l2, t0):
    text(c, l1, W / 2, 150, 46, SERIF_I, INK, a * E(t, t0, t0 + 0.7), "center")
    text(c, l2, W / 2, 206, 26, SANS, DIM, a * E(t, t0 + 0.35, t0 + 1.05), "center")


def frame(c, t):
    c.clear(C(BG))
    u_sort = E(t, SORT0, SORT1)
    u_rows = E(t, T2, T2 + 1.6)
    u_plane = E(t, T3 + 0.6, T3 + 2.4)
    fade_rows = E(t, T3 - 0.1, T3 + 0.6)
    a_end = E(t, T4 + 0.1, T4 + 0.9)
    a_main = 1 - E(t, T4 - 0.6, T4)

    # scene 0 title
    a0 = E(t, 0.2, 1.0) * (1 - E(t, T1 - 0.5, T1))
    tracked(
        c,
        "ADVENT OF CLAUDE SCIENCE",
        W / 2,
        72,
        20,
        SANS_SB,
        GOLD,
        0.9 * E(t, 0.1, 0.8) * a_main,
    )
    text(
        c, "One direction for white animals", W / 2, 230, 52, SERIF_I, INK, a0, "center"
    )
    text(
        c,
        "learned from squirrels, inside a biology image model",
        W / 2,
        286,
        26,
        SANS,
        DIM,
        a0,
        "center",
    )
    # scene headers
    a1 = E(t, T1, T1 + 0.6) * (1 - E(t, T2 - 0.4, T2))
    if t < T2:
        header(
            c,
            t,
            a1,
            "Average white squirrel minus average gray one",
            "one direction in BioCLIP 2's image embedding",
            T1,
        )
    if t < T2:
        legend_a = E(t, 1.8, 2.4) * (1 - E(t, T2 - 0.5, T2))
        for j, (lab, col) in enumerate([("normal", GRAY_PT), ("white form", GOLD_PT)]):
            lx = W / 2 - 110 + j * 190
            c.drawCircle(lx, 1210, 6, skia.Paint(AntiAlias=True, Color4f=C(col, legend_a)))
            text(c, lab, lx + 14, 1218, 22, SANS, DIM, legend_a)
    a2 = E(t, T2, T2 + 0.6) * (1 - E(t, T3 - 0.4, T3))
    if T2 <= t < T3:
        header(
            c,
            t,
            a2,
            "Built from squirrels, tested on birds",
            "how often a white animal outranks a normal one (chance = 50%)",
            T2 + 0.3,
        )
    if T2 <= t < T3:
        for j, (lab, col) in enumerate([("normal", GRAY_PT), ("white form", GOLD_PT)]):
            lx = W / 2 - 120 + j * 190
            c.drawCircle(lx, 254, 6, skia.Paint(AntiAlias=True, Color4f=C(col, a2)))
            text(c, lab, lx + 14, 262, 22, SANS, DIM, a2)
        text(c, "white direction \u2192", W - 60, 262, 22, SANS_SB, GOLD,
             a2 * E(t, T2 + 4.0, T2 + 4.6), "right")
    a3 = E(t, T3, T3 + 0.6) * a_main
    if t >= T3:
        header(
            c,
            t,
            a3,
            "Black squirrels have their own direction",
            "and black squirrels outscore gray ones on the white one too",
            T3 + 0.3,
        )

    # dots
    vis_rows = [
        E(t, T2 + 1.2 + 0.9 * (i - 1), T2 + 2.0 + 0.9 * (i - 1))
        if i > 0
        else E(t, 0.6, 1.6)
        for i in range(5)
    ]
    for d in DOTS:
        i = d["sp"]
        a = vis_rows[i] * a_main * (1 - fade_rows * (i > 0))
        if a <= 0.003:
            continue
        g = row_geom(i, u_rows)
        ty = g["track_y"] + d["j"] * g["jit"]
        if i == 0:
            cx = W / 2 + d["cx"] * 230
            cy = 880 + d["cy"] * 85 + 6 * np.sin(t * 1.3 + d["ph"])
            x, y = lerp(cx, d["x"], u_sort), lerp(cy, ty, u_sort)
            if u_plane > 0:
                px, py = plane_xy(d["wc"], d["bc"])
                x, y = lerp(x, px, u_plane), lerp(y, py, u_plane)
        else:
            enter = vis_rows[i]
            x, y = lerp(W + 40 + d["cx"] * 40, d["x"], enter), ty
        a *= 1 - 0.4 * u_plane * (not d["white"])
        dot(c, x, y, d["white"], a, r=lerp(5.0, 3.6, u_rows) if i == 0 else 3.6)
    # black squirrels fly in on scene 3
    for k, d in enumerate(BLACK):
        ub = E(t, T3 + 1.6 + 0.008 * k, T3 + 2.6 + 0.008 * k)
        if ub <= 0:
            continue
        px, py = plane_xy(d["wc"], d["bc"])
        dot(
            c,
            lerp(px, px - 40, 1 - ub),
            lerp(py - 160, py, ub),
            False,
            ub * a_main,
            r=4.8,
            col=VIOLET,
        )
        glow(c, px, py, 8, VIOLET, 0.18 * ub * a_main, 6)

    # tracks, labels, percentages
    for i, (s, name) in enumerate(SP):
        a = vis_rows[i] * a_main * (1 - fade_rows)
        if i == 0:
            a *= E(t, SORT0, SORT1)
        if a <= 0.003:
            continue
        g = row_geom(i, u_rows)
        c.drawLine(
            X0 - 10,
            g["track_y"] + g["jit"] + 12,
            X1 + 10,
            g["track_y"] + g["jit"] + 12,
            skia.Paint(AntiAlias=True, StrokeWidth=1.2, Color4f=C(DIM, 0.35 * a)),
        )
        if i == 0 and u_rows < 1:
            # scene-1 arrow and claim
            aa = E(t, ARR, ARR + 0.8) * (1 - E(t, T2 - 0.5, T2))
            y = g["track_y"] + g["jit"] + 52
            xa, xb = (
                XS(
                    np.median(
                        [d["wc"] for d in DOTS if d["sp"] == 0 and not d["white"]]
                    )
                ),
                XS(np.median([d["wc"] for d in DOTS if d["sp"] == 0 and d["white"]])),
            )
            xe = lerp(xa, xb, E(t, ARR, ARR + 0.9))
            p = skia.Paint(
                AntiAlias=True,
                StrokeWidth=3,
                Color4f=C(GOLD, aa),
                StrokeCap=skia.Paint.kRound_Cap,
            )
            c.drawLine(xa, y, xe, y, p)
            c.drawLine(xe, y, xe - 14, y - 9, p)
            c.drawLine(xe, y, xe - 14, y + 9, p)
            text(
                c,
                "white direction",
                (xa + xb) / 2,
                y + 40,
                24,
                SANS_SB,
                GOLD,
                aa,
                "center",
            )
            ac = E(t, ARR + 0.6, ARR + 1.2) * (1 - E(t, T2 - 0.5, T2))
            text(
                c,
                f"A white squirrel outranks a gray one {PCT[s]}% of the time",
                W / 2,
                1090,
                30,
                SANS_SB,
                INK,
                ac,
                "center",
            )
            text(
                c,
                "on iNaturalist photos not used to build it",
                W / 2,
                1132,
                24,
                SANS,
                DIM,
                ac,
                "center",
            )
        ar = a * (u_rows if i == 0 else 1)
        text(c, name, 60, g["label_y"], 26, SANS_SB, INK, ar)
        text(c, f"{PCT[s]}%", W - 60, g["pct_y"], 34, SANS_B, GOLD, ar, "right")

    # tiles in rows (scenes 1-2)
    for i, keys in ROW_TILES.items():
        a = vis_rows[i] * a_main * (1 - fade_rows * (i > 0))
        if i == 0:
            a *= E(t, 1.2, 2.2)
        if a <= 0.003:
            continue
        g = row_geom(i, u_rows)
        xs = tile_xs(len(keys), u_rows)
        for j, k in enumerate(keys):
            tl = TILES[k]
            tx, ty, sz = xs[j], g["tile_y"], g["tile"]
            if i > 0:
                tx = lerp(W + 120, tx, vis_rows[i])
            dx = XS(tl["wc"])
            dy = g["track_y"] + g["jit"] * 0.0
            if i == 0 and u_plane > 0:
                if tl["kind"] == "white" and j != len(keys) - 1:
                    a2_ = a * (1 - fade_rows)
                    draw_tile(c, k, tx, ty, sz, a2_)
                    continue
                px, py = plane_xy(tl["wc"], tl["bc"])
                slot = {
                    "normal": (lerp(W / 2 - 300, W / 2 - 160, j), 1266),
                    "white": (930, 1010),
                }[tl["kind"]]
                tx, ty, sz = (
                    lerp(tx, slot[0], u_plane),
                    lerp(ty, slot[1], u_plane),
                    lerp(sz, 116, u_plane),
                )
                dx, dy = lerp(dx, px, u_plane), lerp(dy, py, u_plane)
            la = a * (E(t, SORT1, SORT1 + 0.6) if i == 0 else 1)
            if i == 0 and u_plane > 0:
                la = a * u_plane
            c.drawLine(
                tx,
                ty + sz / 2 * np.sign(dy - ty),
                dx,
                dy,
                skia.Paint(AntiAlias=True, StrokeWidth=1.3, Color4f=C(DIM, 0.45 * la)),
            )
            rc = {"white": GOLD_PT, "normal": GRAY_PT, "black": VIOLET}[tl["kind"]]
            c.drawCircle(dx, dy, 6.5, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style,
                                                  StrokeWidth=2, Color4f=C(rc, 0.95 * la)))
            draw_tile(c, k, tx, ty, sz, a)

    # scene 3: axes and black tiles
    if u_plane > 0:
        a = E(t, T3 + 2.0, T3 + 2.8) * a_main  # axes after the tiles have landed
        x0, y0 = plane_xy(-0.06, -0.12)
        p = skia.Paint(AntiAlias=True, StrokeWidth=1.6, Color4f=C(DIM, 0.5 * a))
        c.drawLine(x0, y0 + 20, X1 + 20, y0 + 20, p)
        c.drawLine(x0 - 20, y0 + 20, x0 - 20, 510, p)
        text(c, "white direction →", X1 + 20, y0 + 56, 24, SANS_SB, GOLD, a, "right")
        c.save()
        c.rotate(-90, x0 - 34, 510)
        text(c, "black direction →", x0 - 34, 510, 24, SANS_SB, VIOLET, a, "right")
        c.restore()
        bk = sorted(
            [k for k in TILES if TILES[k]["kind"] == "black"],
            key=lambda k: TILES[k]["wc"],
        )
        for j, k in enumerate(bk):
            ab = E(t, T3 + 2.2 + 0.25 * j, T3 + 2.9 + 0.25 * j) * a_main
            tx, ty = 330 + j * 150, 350
            px, py = plane_xy(TILES[k]["wc"], TILES[k]["bc"])
            c.drawLine(
                tx,
                ty + 58,
                px,
                py,
                skia.Paint(AntiAlias=True, StrokeWidth=1.3, Color4f=C(DIM, 0.45 * ab)),
            )
            draw_tile(c, k, tx, ty, 116, ab)
        al = E(t, T3 + 3.2, T3 + 3.9) * a_main
        for j, (lab, col) in enumerate(
            [("normal", GRAY_PT), ("white form", GOLD_PT), ("black", VIOLET)]
        ):
            lx = W / 2 - 240 + j * 175
            c.drawCircle(
                lx, 254, 6, skia.Paint(AntiAlias=True, Color4f=C(col, al))
            )
            text(c, lab, lx + 14, 262, 22, SANS, DIM, al)

    # end card
    if a_end > 0:
        tracked(
            c, "ADVENT OF CLAUDE SCIENCE", W / 2, 420, 20, SANS_SB, GOLD, 0.9 * a_end
        )
        text(
            c,
            "Model: BioCLIP 2 (Imageomics)",
            W / 2,
            520,
            28,
            SANS,
            INK,
            a_end,
            "center",
        )
        text(
            c,
            "Photos (cropped): iNaturalist, CC BY / CC0",
            W / 2,
            572,
            28,
            SANS,
            INK,
            a_end,
            "center",
        )
        names = sorted({v["name"] for v in CRED.values()}, key=str.lower)
        lines, cur = [], ""
        for n in names:
            nxt = (cur + " · " + n) if cur else n
            if font(SANS, 21).measureText(nxt) > 900:
                lines.append(cur)
                cur = n
            else:
                cur = nxt
        lines.append(cur)
        lines = [ln + " ·" for ln in lines[:-1]] + lines[-1:]  # a name never runs into the next line's
        for j, ln in enumerate(lines):
            text(c, ln, W / 2, 630 + j * 34, 21, SANS, DIM, a_end, "center")
        text(
            c,
            "github.com/musharna · made with Claude Code",
            W / 2,
            690 + len(lines) * 34,
            26,
            SANS_SB,
            GOLD,
            a_end,
            "center",
        )


# ---------- post
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
_rr = ((xx_ - W / 2) / (W * 0.62)) ** 2 + ((yy_ - H / 2) / (H * 0.62)) ** 2
VIG = (1 - 0.30 * np.clip(_rr, 0, 1.4) ** 1.6)[..., None]
GRAIN = [
    np.random.default_rng(k).normal(0, 1, (H, W)).astype(np.float32) for k in range(8)
]


def post(rgb, t):
    f = rgb.astype(np.float32)
    sm = np.asarray(
        Image.fromarray(rgb).resize((W // 4, H // 4), Image.BILINEAR), np.float32
    )
    lum = sm.max(-1, keepdims=True)
    bim = Image.fromarray(
        np.clip(sm * np.clip((lum - 170) / 85, 0, 1), 0, 255).astype(np.uint8)
    )
    b2 = np.asarray(
        bim.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR),
        np.float32,
    )
    x = (f + 0.35 * b2) / 255
    x = np.where(x > 0.8, 0.8 + 0.2 * (1 - np.exp(-(x - 0.8) / 0.2)), x) * 0.985 + 0.01
    x = x * VIG + GRAIN[int(t * FPS) % len(GRAIN)][..., None] * 0.006
    return np.clip(x * 255, 0, 255).astype(np.uint8)


_surf = None


def render(t, sub=3, shutter=0.4):
    global _surf, _arr
    if _surf is None:
        _arr = np.zeros((H, W, 4), np.uint8)
        _surf = skia.Surface(_arr)
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(sub):
        with _surf as c:
            frame(c, t + ((k + 0.5) / sub - 0.5) * shutter / FPS)
        acc += _arr[..., :3]
    return post((acc / sub).astype(np.uint8), t)


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s, sub=1)).save(f"still_{s:04.1f}.png")
        sys.exit(0)
    n = int(T_END * FPS)
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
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
            "-crf",
            "17",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "coats.mp4",
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for k, b in enumerate(pool.imap(job, range(n), chunksize=4)):
            ff.stdin.write(b)
            if k % 150 == 0:
                print(k, "/", n, flush=True)
    ff.stdin.close()
    ff.wait()
    print("wrote coats.mp4", n, "frames", n / FPS, "s")
