"""Animation, white-only follow-up to Day 7. Beats: Day 7's five white animals named by BioCLIP 2; white photos named
right vs normal ones per species (dots = photos); a fix trained on other species; its cost on normal photos.
Input data/white.json. Output white.mp4 (silent, 1080x1350, 30 fps).
Usage: ~/advent-work/.venv-video/bin/python white.py [t ...] (stills) | cover (cover_white.png) | (video)"""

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
from PIL import Image, ImageOps

W, H, FPS = 1080, 1350, 30
FONTS = "/home/mjarnold/advent-work/day08-id/fonts/"
PAPER, INK, DIM, RULE = (243, 238, 228), (36, 31, 27), (112, 102, 92), (214, 205, 190)
RUST, OK_G, BAD_R = (164, 72, 40), (40, 140, 90), (196, 58, 46)
GOLD, BLUE = (
    (222, 150, 30),
    (92, 112, 158),
)  # Day 7's code: white form gold, normal gray-blue
SERIF_I = skia.Typeface.MakeFromFile(FONTS + "Fraunces-Italic-Title.ttf")
SANS = skia.Typeface.MakeFromFile(FONTS + "Inter-Regular.ttf")
SANS_SB = skia.Typeface.MakeFromFile(FONTS + "Inter-SemiBold.ttf")
SANS_B = skia.Typeface.MakeFromFile(FONTS + "Inter-Display-Bold.ttf")
D = json.load(open("data/white.json"))
ROWS, DAY7, HARM = D["rows"], D["day7"], D["harm"]
QH = D["q_harm"]

# timeline (s)
T_NAMES, T_ROWS, T_FIX, T_COST, T_COST_FIX, T_ADAPT, T_END, T_STOP = 3.0, 7.0, 15.5, 23.5, 25.0, 29.6, 34.6, 40.0
Y0, RH, XD, PITCH, DEPTH = 296, 168, 404, 17.0, 3
XR = 800  # right column


def E(t, a, b):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def C(rgb, a=1.0):
    return skia.Color4f(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, max(0.0, min(1.0, a)))


def font(tf, size):
    f = skia.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def text(c, s, x, y, size, tf, col, a, align="left"):
    if a <= 0.003:
        return 0
    f = font(tf, size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    c.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    return w


def tracked(c, s, x, y, size, tf, col, a, track=0.18):
    f = font(tf, size)
    ws = [f.measureText(ch) for ch in s]
    xx = x - (sum(ws) + track * size * (len(s) - 1)) / 2
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a))
    for ch, w in zip(s, ws):
        c.drawString(ch, xx, y, f, p)
        xx += w + track * size


BOX = json.load(open("/home/mjarnold/advent-work/coat-direction/data/bbox.json"))
CHOSEN = json.load(open("/home/mjarnold/advent-work/coat-direction/data/chosen.json"))
BOX_BY_ID = {v["photo_id"]: BOX[k] for k, v in CHOSEN.items() if k in BOX}


def load_square(path, pid, px=360):
    """Square crop around the animal's box (Day 7 bbox.json) with a margin; levels stretched (1% clip)."""
    im = ImageOps.autocontrast(Image.open(path).convert("RGB"), cutoff=1)
    x0, y0, x1, y1 = BOX_BY_ID[pid]
    s = int(min(max(x1 - x0, y1 - y0) * 1.15, *im.size))
    l = int(min(max((x0 + x1) / 2 - s / 2, 0), im.size[0] - s))
    t = int(min(max((y0 + y1) / 2 - s / 2, 0), im.size[1] - s))
    a = np.asarray(im.crop((l, t, l + s, t + s)).resize((px, px), Image.LANCZOS))
    rgba = np.ascontiguousarray(np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]))
    return skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)


IMG = [load_square(d["path"], d["photo_id"]) for d in DAY7]


def mark(c, x, y, ok, a, size=1.0):
    col = OK_G if ok else BAD_R
    c.drawCircle(x, y, 14 * size, skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    p = skia.Paint(
        AntiAlias=True,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=3.2 * size,
        Color4f=C(PAPER, a),
        StrokeCap=skia.Paint.kRound_Cap,
        StrokeJoin=skia.Paint.kRound_Join,
    )
    path = skia.Path()
    if ok:
        path.moveTo(x - 6 * size, y)
        path.lineTo(x - 1.5 * size, y + 4.5 * size)
        path.lineTo(x + 6.5 * size, y - 5 * size)
    else:
        for sx in (1, -1):
            path.moveTo(x - 5 * size * sx, y - 5 * size)
            path.lineTo(x + 5 * size * sx, y + 5 * size)
    c.drawPath(path, p)


def photo(c, img, cx, cy, s, a, rot=0.0, edge=None):
    """A print with a white border centered at (cx, cy)."""
    if a <= 0.003:
        return
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    b = max(5, s * 0.055)
    rect = skia.Rect.MakeXYWH(-s / 2 - b, -s / 2 - b, s + 2 * b, s + 2 * b)
    sh = skia.Paint(AntiAlias=True, Color4f=C((60, 40, 20), 0.25 * a))
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
    c.drawRect(rect.makeOffset(3, 7), sh)
    c.drawRect(rect, skia.Paint(AntiAlias=True, Color4f=C((252, 250, 245), a)))
    c.drawImageRect(
        img,
        skia.Rect.MakeXYWH(-s / 2, -s / 2, s, s),
        skia.SamplingOptions(skia.CubicResampler.Mitchell()),
        skia.Paint(AntiAlias=True, Alphaf=a),
    )
    if edge:
        c.drawRect(
            rect,
            skia.Paint(
                AntiAlias=True,
                Style=skia.Paint.kStroke_Style,
                StrokeWidth=3,
                Color4f=C(edge, a),
            ),
        )
    c.restore()


def dot(c, x, y, r, col, a, filled):
    if a <= 0.003 or r <= 0.05:
        return
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a))
    if not filled:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(max(1.2, r * 0.32))
        r -= p.getStrokeWidth() / 2
    c.drawCircle(x, y, r, p)


def lerp(a, b, u):
    return a + (b - a) * u


# ---------- titles ----------
def header(c, t, cover=False):
    tracked(
        c,
        "ADVENT OF CLAUDE SCIENCE",
        W / 2,
        64,
        20,
        SANS_SB,
        RUST,
        1,
    )
    if cover:
        titles = [(-1, 99, "It can tell a hawk is white. It often can't name it.")]
        subs = [(-1, 99, "Day 7 follow-up · BioCLIP 2, naming among 1,431 US species")]
    else:
        titles = [
            (-1.0, T_ROWS - 0.4, "Day 7: BioCLIP 2 can tell these are white"),
            (T_ROWS, T_FIX - 0.4, "White hawks and sparrows get misnamed"),
            (T_FIX, T_COST - 0.4, "Show it white photos of the same species"),
            (T_COST, T_ADAPT - 0.4, "Normal photos barely change"),
            (T_ADAPT, T_END - 0.4, "A general fix costs normal photos"),
            (T_END, 99, "Same-species white photos help, at no cost"),
        ]
        subs = [
            (-1.0, T_NAMES - 0.2, "white animals from the Day 7 post"),
            (T_NAMES - 0.2, T_ROWS - 0.4, "but what does it call them?"),
            (
                T_ROWS,
                T_FIX - 0.4,
                "each dot is one photo of a white animal · filled = named right",
            ),
            (
                T_FIX,
                T_COST - 0.4,
                "one extra reference per species: the average of its white photos by other observers",
            ),
            (T_COST, T_ADAPT - 0.4, f"each dot is one normal photo, {D['n_species_all']} species"),
            (T_ADAPT, T_END - 0.4, "one add-on trained on other species, no white photos of the species needed"),
            (
                T_END,
                99,
                "BioCLIP 2, 1,431 US species · white animals from Day 7's five species",
            ),
        ]
    for rows, y, size, tf, col in (
        (titles, 140, 46 if cover else 50, SERIF_I, INK),
        (subs, 186, 22, SANS, DIM),
    ):
        for a0, a1, s in rows:
            a = 1.0 if cover else E(t, a0 + 0.15, a0 + 0.8) * (1 - E(t, a1, a1 + 0.35))
            if a > 0.003:
                text(c, s, W / 2, y, size, tf, col, a, "center")


# ---------- beat 1 -> 2: Day 7 photos, then they become row icons ----------
def day7(c, t, cover=False):
    u = 1.0 if cover else E(t, T_ROWS - 0.6, T_ROWS + 0.5)  # 0 = big row, 1 = row icons
    a_all = 1.0 if cover else 1 - E(t, T_COST - 0.6, T_COST)
    for i, d in enumerate(DAY7):
        cx0, cy0, s0 = 132 + i * 204, 470, 186
        cx1, cy1, s1 = 124, Y0 + RH * i + RH / 2, 124
        a = a_all
        hawk = not d["right"]
        cx, cy, s = lerp(cx0, cx1, u), lerp(cy0, cy1, u), lerp(s0, s1, u)
        photo(
            c,
            IMG[i],
            cx,
            cy,
            s,
            a,
            rot=(-1.5 + i * 0.8) * (1 - u),
            edge=BAD_R if (hawk and u < 0.5 and (cover or t > T_NAMES + 0.7)) else None,
        )
        # beat 1 caption: species, then the model's name
        ab = a * (1 - u)
        text(c, d["common"], cx0, cy0 + s0 / 2 + 42, 21, SANS_SB, INK, ab, "center")
        an = ab * (1.0 if cover else E(t, T_NAMES + 0.35 * i, T_NAMES + 0.35 * i + 0.4))
        if an > 0.003:
            mark(c, cx0, cy0 + s0 / 2 + 132, d["right"], an, 0.85)
            nm = d["named"]
            text(
                c,
                nm,
                cx0,
                cy0 + s0 / 2 + 176,
                20,
                SANS_SB,
                OK_G if d["right"] else BAD_R,
                an,
                "center",
            )
    if not cover:
        out = 1 - E(t, T_ROWS - 0.8, T_ROWS - 0.4)
        y = 470 + 85 + 90
        a1 = E(t, T_NAMES - 0.3, T_NAMES) * out
        c.drawRect(skia.Rect.MakeLTRB(60, y - 34, W - 60, y - 33), skia.Paint(Color4f=C(RULE, a1)))
        text(c, "BioCLIP 2 calls it", W / 2, y - 2, 19, SANS, DIM, a1, "center")
        a2 = E(t, T_NAMES + 2.0, T_NAMES + 2.6) * out
        text(c, "Hawaiian Hawk is a different species, found only in Hawaii", W / 2, 900, 28, SERIF_I, INK, a2,
             "center")


# ---------- beats 2-3: dots per species ----------
def row_layout(n):
    return [
        (XD + (k // DEPTH) * PITCH + PITCH / 2, (k % DEPTH) * PITCH) for k in range(n)
    ]


LAYOUT = []
for r in ROWS:
    ph = r["photos"]
    order = sorted(
        range(len(ph)), key=lambda k: (not ph[k][0], k)
    )  # named right before the fix, first
    LAYOUT.append({k: row_layout(len(ph))[j] for j, k in enumerate(order)})
LAYOUT_A = []  # same, sorted by the answer after the fix
for r in ROWS:
    ph = r["photos"]
    order = sorted(range(len(ph)), key=lambda k: (not ph[k][1], not ph[k][0], k))
    LAYOUT_A.append({k: row_layout(len(ph))[j] for j, k in enumerate(order)})


def rows(c, t, cover=False):
    a_in = (
        1.0
        if cover
        else E(t, T_ROWS + 0.3, T_ROWS + 1.0) * (1 - E(t, T_COST - 0.6, T_COST))
    )
    if a_in <= 0.003:
        return
    for i, r in enumerate(ROWS):
        y = Y0 + RH * i
        hurt = r["common"] in ("Red-tailed hawk", "House sparrow")
        if i < len(ROWS) - 1:
            c.drawRect(
                skia.Rect.MakeLTRB(60, y + RH - 0.6, W - 60, y + RH + 0.6),
                skia.Paint(Color4f=C(RULE, a_in)),
            )
        text(c, r["common"], 208, y + 56, 23, SANS_SB, INK, a_in)
        text(c, f"{len(r['photos'])} white photos", 208, y + 86, 20, SANS, DIM, a_in)
        ph, lay = r["photos"], LAYOUT[i]
        n = len(ph)
        dy0 = y + 40
        # normal-photo rate as a marker on the dot strip
        kn = r["normal"] * n
        xn = XD + np.ceil(kn / DEPTH) * PITCH
        am = a_in * (1.0 if cover else E(t, T_ROWS + 1.6, T_ROWS + 2.2))
        c.drawRect(
            skia.Rect.MakeLTRB(xn - 1, dy0 - 14, xn + 1, dy0 + DEPTH * PITCH + 2),
            skia.Paint(Color4f=C(BLUE, am)),
        )
        text(c, "normal", xn, dy0 - 18, 20, SANS_SB, BLUE, am, "center")
        n_now = 0
        for k in range(n):
            x0_, y0_ = lay[k]
            x1_, y1_ = LAYOUT_A[i][k]
            ur = 0.0 if cover else E(t, T_FIX + 4.4, T_FIX + 5.4)
            x, yy = lerp(x0_, x1_, ur), lerp(y0_, y1_, ur)
            b, af, _ = ph[k]
            ap = (
                1.0 if cover else E(t, T_ROWS + 0.5 + 0.02 * k, T_ROWS + 0.8 + 0.02 * k)
            )
            # flip with a stagger across rows during the fix beat
            tf = T_FIX + 0.6 + 0.6 * i + 0.03 * k
            f = 0.0 if cover else E(t, tf, tf + 0.25)  # cover shows the state before the fix
            filled = af if f >= 0.5 else b
            n_now += filled
            ring = 0.0
            if b != af and not cover:
                ring = np.exp(-(((t - tf - 0.2) / 0.35) ** 2))
            col = GOLD
            dot(
                c,
                x,
                dy0 + yy + PITCH / 2,
                6.6 * (1 + 0.4 * ring),
                col,
                a_in * ap,
                filled,
            )
            if ring > 0.02:
                dot(
                    c,
                    x,
                    dy0 + yy + PITCH / 2,
                    10 + 6 * ring,
                    OK_G if af else BAD_R,
                    a_in * ring,
                    False,
                )
        # right column: share named right
        pc = 100 * n_now / n
        a_n = a_in * (1.0 if cover else E(t, T_ROWS + 1.2, T_ROWS + 1.8))
        text(
            c,
            f"{pc:.0f}%",
            W - 64,
            y + 66,
            46,
            SANS_B,
            INK,
            a_n,
            "right",
        )
        text(c, "white, named right", W - 64, y + 92, 20, SANS, DIM, a_n, "right")
        text(c, f"normal photos {100 * r['normal']:.0f}%", W - 64, y + 120, 20, SANS_SB, BLUE, am, "right")
        if not cover:
            b0 = round(100 * sum(p[0] for p in ph) / n)
            d = round(100 * sum(p[1] for p in ph) / n) - b0
            ad = a_in * E(t, T_FIX + 1.4 + 0.6 * i, T_FIX + 1.9 + 0.6 * i)
            sign = "+" if d >= 0 else chr(0x2212)
            text(c, f"before fix {b0}%  ({sign}{abs(d)})", W - 64, y + 146, 18, SANS_SB,
                 OK_G if d > 0 else (DIM if d == 0 else BAD_R), ad, "right")
        # wrong names for the hurt species, before the fix
        if hurt:
            aw = (
                a_in
                * (1.0 if cover else E(t, T_ROWS + 2.6, T_ROWS + 3.2))
                * (1 if cover else 1 - E(t, T_FIX, T_FIX + 0.4))
            )
            s = "called: " + " · ".join(f"{nm} ×{k}" for nm, k in r["wrong"][:2])
            fs = 27
            while font(SERIF_I, fs).measureText(s) > 600:
                fs -= 1
            text(c, s, 208, y + 136, fs, SERIF_I, INK, aw)


def legend(c, t, cover=False):
    a = 1.0 if cover else E(t, T_ROWS + 1.6, T_ROWS + 2.2) * (1 - E(t, T_COST - 0.6, T_COST))
    if a <= 0.003:
        return
    y = Y0 + RH * len(ROWS) + 44
    x = W / 2 - 330
    dot(c, x, y - 7, 7, GOLD, a, True)
    x += 14 + text(c, "named right", x + 14, y, 21, SANS, DIM, a)
    dot(c, x + 30, y - 7, 7, GOLD, a, False)
    x += 44 + text(c, "misnamed", x + 44, y, 21, SANS, DIM, a)
    c.drawRect(skia.Rect.MakeLTRB(x + 40, y - 20, x + 42, y + 4), skia.Paint(Color4f=C(BLUE, a)))
    text(c, "rate on normal photos, no fix", x + 54, y, 21, SANS, DIM, a)


# ---------- beat 4: normal photos ----------
NN = D["n_normal_all"]
NB = int(round(HARM["before"] * NN))
COLS = 98
GP = 9.6
rng = np.random.default_rng(3)
# which dots flip is drawn at random to match the true counts of each fix
lost = set(rng.choice(NB, HARM["lost"], replace=False).tolist())
gained = set((NB + rng.choice(NN - NB, HARM["gained"], replace=False)).tolist())
q_lost = set(rng.choice(NB, QH["lost"], replace=False).tolist())
q_gained = set((NB + rng.choice(NN - NB, QH["gained"], replace=False)).tolist())
GX0 = (W - COLS * GP) / 2
GY0 = 340


def state(k, lo, ga):
    """(filled, color) of normal photo k after a fix with these lost / gained sets."""
    if k in lo:
        return False, BAD_R
    if k in ga:
        return True, OK_G
    return k < NB, BLUE


def cost(c, t):
    a = E(t, T_COST - 0.2, T_COST + 0.6) * (1 - E(t, T_END, T_END + 0.5))
    if a <= 0.003:
        return
    xs = GX0 + (np.arange(NN) % COLS) * GP + GP / 2
    ys = GY0 + (np.arange(NN) // COLS) * GP + GP / 2
    nrow = NN // COLS + 1
    right = 0
    for k in range(NN):
        delay = (k / NN) * 1.2
        f1 = E(t, T_COST_FIX + delay, T_COST_FIX + delay + 0.3)
        f2 = E(t, T_ADAPT + delay, T_ADAPT + delay + 0.3)
        if f2 >= 0.5:
            filled, col = state(k, lost, gained)
        elif f1 >= 0.5:
            filled, col = state(k, q_lost, q_gained)
        else:
            filled, col = k < NB, BLUE
        right += filled
        appear = E(t, T_COST + (k / NN) * 0.8, T_COST + (k / NN) * 0.8 + 0.25)
        dot(c, xs[k], ys[k], 3.6 if col == BLUE else 5.4, col, a * appear, filled)
    yb = GY0 + nrow * GP + 70
    text(c, f"{100 * right / NN:.0f}%", W / 2 - 150, yb, 64, SANS_B, INK, a, "right")
    text(c, f"of {NN:,} normal photos named right", W / 2 - 130, yb - 8, 26, SANS, DIM, a)
    for t0, t1, lab, h in ((T_COST_FIX, T_ADAPT, "with the white-photo reference", QH),
                           (T_ADAPT, 99, "with the general fix", HARM)):
        au = a * E(t, t0 + 1.4, t0 + 1.8) * (1 - E(t, t1, t1 + 0.3))
        if au <= 0.003:
            continue
        parts = [(f"{lab}: ", INK), (f"{h['lost']} newly wrong", BAD_R), (", ", INK),
                 (f"{h['gained']} newly right", OK_G)]
        ws = [font(SANS_SB, 26).measureText(p) for p, _ in parts]
        x0 = W / 2 - sum(ws) / 2
        for (p, col), w in zip(parts, ws):
            text(c, p, x0, yb + 52, 26, SANS_SB, col, au)
            x0 += w


def pct(r, j):
    return round(100 * sum(p[j] for p in r["photos"]) / len(r["photos"]))


def closing(c, t):
    a = E(t, T_END + 0.2, T_END + 0.9)
    if a <= 0.003:
        return
    bg = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(90, 280, W - 90, 1250), 24, 24)
    c.drawRRect(bg, skia.Paint(AntiAlias=True, Color4f=C((250, 246, 238), 0.97 * a)))
    R = {r["common"]: r for r in ROWS}
    hk, sp, cr = R["Red-tailed hawk"], R["House sparrow"], R["American crow"]
    nb, nq, na = (round(100 * v) for v in (HARM["before"], QH["after"], HARM["after"]))
    y = 400
    text(c, "With white photos of the same species", W / 2, y, 34, SERIF_I, INK, a, "center")
    text(c, "White hawks, named right", W / 2, y + 56, 23, SANS, DIM, a, "center")
    text(c, f"{pct(hk, 0)}% \u2192 {pct(hk, 1)}%", W / 2, y + 160, 100, SANS_B, OK_G, a, "center")
    text(c, f"sparrows {pct(sp, 0)} \u2192 {pct(sp, 1)}  \u00b7  crows {pct(cr, 0)} \u2192 {pct(cr, 1)}"
         f"  \u00b7  normal photos {nb}% \u2192 {nq}%", W / 2, y + 214, 24, SANS_SB, INK, a, "center")
    g = 100 * np.mean([np.mean([p[1] for p in r["photos"]]) - np.mean([p[0] for p in r["photos"]]) for r in ROWS])
    text(c, f"all five species: +{g:.1f} points on average, short of the +10 set in advance", W / 2, y + 250, 21,
         SANS, DIM, a, "center")
    y = 860
    text(c, "General fix, no white photos of that species", W / 2, y, 34, SERIF_I, INK, a, "center")
    text(c, "Normal photos, named right", W / 2, y + 56, 23, SANS, DIM, a, "center")
    text(c, f"{nb}% \u2192 {na}%", W / 2, y + 160, 100, SANS_B, BAD_R, a, "center")
    text(c, f"it does more for white hawks ({pct(hk, 0)} \u2192 {pct(hk, 2)}), less for sparrows "
         f"({pct(sp, 0)} \u2192 {pct(sp, 2)})", W / 2, y + 214, 24, SANS_SB, INK, a, "center")


def frame(c, t, cover=False):
    c.clear(C(PAPER))
    header(c, t, cover)
    if cover:
        rows(c, 99, cover=True)
        day7(c, 99, cover=True)
        legend(c, 99, cover=True)
    else:
        rows(c, t)
        day7(c, t)
        legend(c, t)
        cost(c, t)
        closing(c, t)
    a_cr = 1.0
    cr = " · ".join(d["credit"] for d in DAY7)
    if cover:
        text(c, "Shown white photos of the same species: hawks 43% \u2192 61%, sparrows 53% \u2192 67%,",
             W / 2, 1224, 23, SANS_SB, INK, 1, "center")
        text(c, "normal photos unchanged. A general fix costs normal photos 81% \u2192 74%.", W / 2, 1256, 23, SANS_SB, INK, 1,
             "center")
    names = [d["credit"] for d in DAY7]
    text(c, "Photos (Day 7, iNaturalist, CC BY / CC0): " + " \u00b7 ".join(names[:2]), W / 2, H - 50, 20, SANS, DIM,
         a_cr, "center")
    text(c, " \u00b7 ".join(names[2:]) + "  \u00b7  cropped, levels adjusted  \u00b7  model: BioCLIP 2 (Imageomics)", W / 2, H - 22, 20, SANS, DIM,
         a_cr, "center")


GRAIN = np.random.default_rng(0).normal(0, 1, (H, W, 1)).astype(np.float32) * 2.2


def render(t, sub=3, shutter=0.5, cover=False):
    global _surf, _arr
    if "_surf" not in globals():
        _arr = np.zeros((H, W, 4), np.uint8)
        _surf = skia.Surface(_arr)
    acc = np.zeros((H, W, 3), np.float32)
    for k in range(sub):
        with _surf as c:
            frame(c, t + ((k + 0.5) / sub - 0.5) * shutter / FPS, cover)
        acc += _arr[..., :3]
    return np.clip(acc / sub + GRAIN, 0, 255).astype(np.uint8)


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if sys.argv[1:] == ["cover"]:
        Image.fromarray(render(0, sub=1, cover=True)).save("cover_white.png")
        sys.exit(0)
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s, sub=1)).save(f"still_{s:04.1f}.png")
        sys.exit(0)
    n = int(T_STOP * FPS)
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
            "18",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "white.mp4",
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
    print("wrote white.mp4", n, "frames", n / FPS, "s")
