"""Day 20 video: C. purpurata form arrows (OrchidCLIP) tried on 36 other orchid species, with two controls.
Numbers and asserts in data.py. CUT=A (default) -> day20.mp4 (1080x1350, 30 fps); CUT=B adds the image-generator
coda; REPLY=1 writes the coda as reply_s7/s8/s9.png. skia-python, ffmpeg.
Usage: python -I day20.py [t ...]  (times = stills in stills/)"""

import contextlib
import functools
import os
import sys

import numpy as np
import skia

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as B
import style as S
from style import SANS, SANS_SB, SERIF_I, E

W, H = S.W, S.H
BG, MINT, CREAM, DIMT, TAN = B.BG, B.MINT, B.CREAM, B.DIMT, B.TAN
MONO, BULK, MORPH, DAY = B.MONO, B.BULK, B.MORPH, B.DAY

# ---------------------------------------------------------------- alpha-aware helpers
GA = [1.0]  # current alpha multiplier
WORDS = [0]  # must-read words drawn (dry pass), for the reading-time check
TA = [1.0]  # extra alpha for titles (they leave first at a cut, so two titles never overlap)


@contextlib.contextmanager
def fade(a):
    old = GA[0]
    GA[0] = old * max(0.0, min(1.0, a))
    try:
        yield
    finally:
        GA[0] = old


def paint(col, a=1.0, stroke=None):
    p = skia.Paint(AntiAlias=True, Color4f=S.C(col, a * GA[0]))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def _text(c, s, x, y, size, tf, col, a, align, count=True):
    if count:
        WORDS[0] += len(s.split())
    return S.text(c, s, x, y, size, tf, col, a * GA[0], align)


def mono(c, s, x, y, size=24, col=DIMT, a=1.0, align="left"):
    return _text(c, s, x, y, size, MONO, col, a, align)


def sans(c, s, x, y, size=30, col=CREAM, a=1.0, align="left", tf=SANS):
    return _text(c, s, x, y, size, tf, col, a, align)


def title(c, s, y=150, size=54):
    _text(c, s, 60, y, size, SERIF_I, CREAM, TA[0], "left")


def credit(c, s, y=1236):
    _text(c, s, 60, y, 18, MONO, DIMT, 0.9, "left", count=False)


@functools.lru_cache(maxsize=256)
def _img(path, w, h, fx, fy, scale):
    return S.photo(path, w, h, fx, fy, scale)


def pic(c, path, x, y, w, h, fx=0.5, fy=0.5, scale=1.0):
    if GA[0] <= 0.003:
        return
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(GA[0])
    c.drawImage(
        _img(path, int(w), int(h), fx, fy, scale), x, y, skia.SamplingOptions(), p
    )


def brackets(c, x, y, w, h, col=MINT, a=0.9, k=22):
    for cx, cy, dx, dy in (
        (x, y, 1, 1),
        (x + w, y, -1, 1),
        (x, y + h, 1, -1),
        (x + w, y + h, -1, -1),
    ):
        c.drawLine(cx, cy, cx + dx * k, cy, paint(col, a, 2.5))
        c.drawLine(cx, cy, cx, cy + dy * k, paint(col, a, 2.5))


def axis01(c, x0, x1, y, lo, hi, ticks, fmt):
    c.drawLine(x0, y, x1, y, paint(MINT, 0.5, 1.5))
    for v in ticks:
        x = x0 + (v - lo) / (hi - lo) * (x1 - x0)
        c.drawLine(x, y, x, y + 10, paint(MINT, 0.5, 1.5))
        _text(c, fmt.format(v), x, y + 38, 24, MONO, DIMT, 1, "center", count=False)


def gen_tag(c, x, y):
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x + 8, y + 8, 182, 36), 4, 4),
        paint(BG, 0.8),
    )
    _text(c, "AI-GENERATED", x + 16, y + 34, 22, MONO, TAN, 1, "left", count=False)


def ground(c):
    c.clear(S.C(BG))
    for x in range(0, W, 45):
        c.drawLine(
            x,
            0,
            x,
            H,
            skia.Paint(AntiAlias=True, Color4f=S.C(MINT, 0.05), StrokeWidth=1),
        )
    for y in range(0, H, 45):
        c.drawLine(
            0,
            y,
            W,
            y,
            skia.Paint(AntiAlias=True, Color4f=S.C(MINT, 0.05), StrokeWidth=1),
        )
    S.text(c, "ADVENT OF CLAUDE SCIENCE · DAY 20", 60, 62, 20, MONO, MINT, 0.9)


def X01(v, lo, hi, x0, x1):
    return x0 + (v - lo) / (hi - lo) * (x1 - x0)


def T(t, a, d=0.45):
    return E(t, a, a + d)


# ---------------------------------------------------------------- scenes: draw(c, t), t = seconds into the scene
# each returns nothing; BUILD[name] = time the last element has finished appearing
def s1(c, t):
    with fade(T(t, 0.15)):
        title(c, "Do orchid form names carry over?")
    with fade(T(t, 0.5)):
        sans(c, "Growers sell Cattleya purpurata by color form:", 60, 215, 32)
    tiles = [("49997472787", "werkhauseri (blue)", 0.5, 0.5, 1.0), ("51230050301", "semi-alba", 0.55, 0.3, 1.6)]
    tw, th, gap = 465, 420, 30
    for k, (i, lab, fx, fy, sc) in enumerate(tiles):
        u = T(t, 0.9 + 0.35 * k, 0.6)
        x, dy = 60 + k * (tw + gap), 24 * (1 - u)
        with fade(u):
            pic(c, f"{BULK}/{i}.jpg", x, 290 + dy, tw, th, fx, fy, sc)
            brackets(c, x - 8, 282 + dy, tw + 16, th + 16)
            mono(c, lab, x, 760, 28, MINT)
    with fade(T(t, 0.9)):
        credit(c, "Photos: Motohiro Sunouchi, Flickr (CC BY 2.0), cropped.")
    with fade(T(t, 2.5)):
        sans(c, "Do the same names mean the same look", 60, 870, 40, CREAM, tf=SANS_SB)
        sans(c, f"in {B.N_SP} other orchid species?", 60, 925, 40, CREAM, tf=SANS_SB)


def s2(c, t):
    with fade(T(t, 0.15)):
        title(c, "1 · Learn an arrow on C. purpurata")
    with fade(T(t, 0.5)):
        sans(c, "C. purpurata photos with a form in the title (the arrow", 60, 215, 28)
        sans(c, "is learned from these), placed by OrchidCLIP, an orchid model:", 60, 253, 28)
    lo, hi, x0, x1 = -0.25, 0.35, 90, 990
    edges = np.linspace(lo, hi, 61)
    bw = (x1 - x0) / 60
    for g, (vals, base, col, lab, n) in enumerate(((B.SLATE, 590, MINT, "labeled coerulea", 326),
                                                    (B.OTHER, 940, DIMT, "other lip colors", 1513))):
        grow = E(t, 1.2 + 0.5 * g, 2.8 + 0.5 * g)
        with fade(T(t, 1.1 + 0.5 * g)):
            h, _ = np.histogram(vals, edges)
            for b, v in enumerate(h):
                if v:
                    hh = 240 * v / h.max() * grow
                    c.drawRect(skia.Rect.MakeXYWH(x0 + b * bw + 1, base - hh, bw - 2, hh), paint(col, 0.85))
            c.drawLine(x0, base, x1, base, paint(col, 0.5, 1.5))
            mono(c, f"{lab} · {n:,}", x0, base + 36, 24, col)
    m = float(np.mean(B.SLATE))
    xa, xb = X01(0, lo, hi, x0, x1), X01(m, lo, hi, x0, x1)
    y, u = 1060, E(t, 3.6, 4.8)
    if u > 0:
        xe = xa + (xb - xa) * u
        c.drawLine(xa, y, xe, y, paint(TAN, 1, 5))
        c.drawPath(skia.Path().moveTo(xe + 14, y).lineTo(xe - 6, y - 12).lineTo(xe - 6, y + 12).close(), paint(TAN))
    with fade(T(t, 3.5)):
        mono(c, "average labeled photo", xa + 40, y + 42, 24, TAN, 1, "right")
    with fade(T(t, 4.6)):
        mono(c, "average coerulea", xb - 40, y + 42, 24, TAN, 1, "left")
    with fade(T(t, 5.2)):
        sans(c, "‘Coerulea’ includes werkhauseri and ardósia.", 60, 1190, 26, DIMT)


def s3(c, t):
    with fade(T(t, 0.15)):
        title(c, "2 · Try the arrow on another species")
    with fade(T(t, 0.5)):
        sans(c, "Phalaenopsis violacea photos on the same arrow:", 60, 215, 30)
    lo, hi, x0, x1 = -0.18, 0.13, 70, 1010
    tw, used = 80, []
    with fade(T(t, 0.8)):
        c.drawLine(x0, 900, x1, 900, paint(MINT, 0.5, 1.5))
        mono(c, "← less coerulea", x0, 940, 24, DIMT)
        mono(c, "more →", x1, 940, 24, DIMT, 1, "right")
    for j, r in enumerate(B.VIO_OPEN):  # sorted low → high score: they land left to right
        s = float(r["s_coerulea"])
        x = x0 + (s - lo) / (hi - lo) * (x1 - x0 - tw)
        lvl = 0
        while any(abs(x - ux) < tw + 4 and ul == lvl for ux, ul in used):
            lvl += 1
        used.append((x, lvl))
        u = T(t, 1.3 + 0.12 * j, 0.5)
        y = 790 - lvl * (tw + 8) - 60 * (1 - u)
        with fade(u):
            pic(c, f"{BULK}/{r['id']}.jpg", x, y, tw, tw)
            col = MINT if r["form"] == "coerulea" else TAN
            c.drawRect(skia.Rect.MakeXYWH(x - 2, y - 2, tw + 4, tw + 4), paint(col, 1, 4))
    with fade(T(t, 1.3)):
        c.drawRect(skia.Rect.MakeXYWH(60, 985, 22, 22), paint(MINT, 1, 4))
        sans(c, "said coerulea", 96, 1005, 28, MINT)
        c.drawRect(skia.Rect.MakeXYWH(360, 985, 22, 22), paint(TAN, 1, 4))
        sans(c, "no form named", 396, 1005, 28, TAN)
        who = sorted({r["ownername"] for r in B.VIO_OPEN})
        credit(c, f"Shown: the {len(B.VIO_OPEN)} of {B.VIO_N} test photos that are openly licensed, cropped.", 1215)
        credit(c, f"Flickr: {', '.join(who)} (CC BY / BY-SA 2.0).", 1243)
    with fade(T(t, 4.4)):
        sans(c, f"Over all {B.VIO_N}: a coerulea photo sits further", 60, 1090, 32, CREAM, tf=SANS_SB)
        sans(c, f"along than a plain one {round(100 * B.VIO_A)}% of the time.", 60, 1135, 32, CREAM, tf=SANS_SB)


def s4(c, t):
    P = B.PERM
    with fade(T(t, 0.15)):
        title(c, "3 · Every species with coerulea photos")
    with fade(T(t, 0.5)):
        sans(c, f"That score for each of {len(B.PER_SP)} species:", 60, 215, 30)
    lo, hi, x0, x1 = 0.5, 1.0, 110, 980
    with fade(T(t, 0.8)):
        axis01(c, x0, x1, 800, lo, hi, [0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "{:.0%}")
    vals, names = list(B.PER_SP.values()), list(B.PER_SP)
    pos = B.swarm(vals, lo, hi, x0, x1, 15)
    for rank, i in enumerate(np.argsort(vals)):
        (x, k), n = pos[i], names[i]
        u = T(t, 1.1 + 0.05 * rank, 0.4)
        with fade(u):
            c.drawCircle(x, 760 - k * 30 - 40 * (1 - u), 13,
                         paint(TAN if n.startswith("Phalaenopsis") else MINT, 0.95))
    with fade(T(t, 1.1)):
        c.drawCircle(80, 930, 12, paint(MINT, 0.9))
        sans(c, "Cattleya, Laelia", 104, 940, 28, MINT)
        c.drawCircle(380, 930, 12, paint(TAN, 0.9))
        sans(c, "Phalaenopsis", 404, 940, 28, TAN)
    with fade(T(t, 3.0)):
        sans(c, f"Average: {P['A']:.0%}.", 60, 1040, 32, CREAM, tf=SANS_SB)
    for v, lab, yy, a in ((P["perm_mean"], "shuffled labels", 470, 3.8), (P["perm_q95"], "shuffled, top 5%", 410, 4.4)):
        x = X01(v, lo, hi, x0, x1)
        u = E(t, a, a + 0.6)
        if u > 0:
            c.drawLine(x, 790, x, 790 - (790 - yy - 12) * u, paint(CREAM, 0.45, 2))
        with fade(T(t, a + 0.4)):
            mono(c, f"{lab} {v:.0%}", x, yy, 24, CREAM, 0.7, "center")
    with fade(T(t, 4.8)):
        sans(c, f"Arrows from shuffled labels reach {P['perm_q95']:.0%}", 60, 1100, 30, CREAM)
        sans(c, "at their top 5%. That is the bar to clear.", 60, 1140, 30, CREAM)


def s5(c, t):
    with fade(T(t, 0.15)):
        title(c, "3 · Every form, with two controls")
    with fade(T(t, 0.5)):
        sans(c, "Same score, averaged over species, one row per lip color:", 60, 215, 28, DIMT)
    lo, hi, x0, x1 = 0.5, 1.0, 290, 850
    y0, dy = 300, 92
    with fade(T(t, 0.8)):
        axis01(c, x0, x1, y0 + 6 * dy - 40, lo, hi, [0.5, 0.6, 0.7, 0.8, 0.9, 1.0], "{:.0%}")
    for j, (f, n, a, q, fg, v) in enumerate(B.ROWS2):
        y = y0 + j * dy
        good = v == "TRANSFERS"
        with fade(T(t, 0.9 + 0.25 * j)):
            c.drawLine(x0, y, x1, y, paint(MINT, 0.12, 1))
            sans(c, f, 60, y + 10, 30, CREAM if good else DIMT, tf=SANS_SB if good else SANS)
            _text(c, f"{n} sp.", 205, y + 9, 24, MONO, DIMT, 1, "left", count=False)
            c.drawCircle(X01(a, lo, hi, x0, x1), y, 10, paint(MINT))
        with fade(T(t, 3.0 + 0.1 * j)):
            c.drawCircle(X01(fg, lo, hi, x0, x1), y + 2, 9, paint(BG))
            c.drawCircle(X01(fg, lo, hi, x0, x1), y + 2, 7, paint(TAN))
        with fade(T(t, 4.4 + 0.1 * j)):
            c.drawLine(X01(q, lo, hi, x0, x1), y - 22, X01(q, lo, hi, x0, x1), y + 22, paint(CREAM, 0.9, 3))
        with fade(T(t, 6.0 + 0.1 * j)):
            mono(c, B.VERD[v], 870, y + 9, 24, MINT if good else DIMT)
    ly = 920
    with fade(T(t, 0.9)):
        c.drawCircle(76, ly - 9, 12, paint(MINT))
        sans(c, "OrchidCLIP arrow", 98, ly, 26, MINT)
    with fade(T(t, 3.0)):
        c.drawCircle(372, ly - 9, 9, paint(TAN))
        sans(c, "color alone (best of 4 color models)", 392, ly, 26, TAN)
    with fade(T(t, 4.4)):
        c.drawLine(76, ly + 22, 76, ly + 58, paint(CREAM, 0.9, 3))
        sans(c, "bar: what shuffled labels reach (top 5%)", 98, ly + 50, 26, CREAM)
    with fade(T(t, 5.8)):
        sans(c, "Carries over = green dot clears the bar.", 60, 1060, 28, CREAM, tf=SANS_SB)
    with fade(T(t, 6.8)):
        sans(c, "Flamed and striped petals: the test failed", 60, 1140, 28, DIMT)
        sans(c, "its own check, so no verdict.", 60, 1178, 28, DIMT)


def s6(c, t):
    with fade(T(t, 0.15)):
        title(c, "Three color forms carry over.", 380, 60)
    with fade(T(t, 0.7)):
        sans(c, f"Coerulea (blue) beats color alone: {B.PERM['A']:.0%} vs {B.COLOR['coerulea']:.0%}.", 60, 470, 34)
        sans(c, "Alba (white) and rubra (red): no clear lead.", 60, 515, 34)
    with fade(T(t, 2.6)):
        sans(c, "Follow-up, blue vs white or semi-alba flowers on", 60, 605, 34)
        sans(c, "judged award plants: in grayscale the model falls", 60, 650, 34)
        sans(c, "to or below the best color-only models.", 60, 695, 34)
        sans(c, "For blue, the lead looks like better color reading.", 60, 755, 30, CREAM, tf=SANS_SB)
    with fade(T(t, 4.4)):
        sans(c, "Semi-alba, suave, vinicolor: unclear or no.", 60, 845, 30, DIMT)


def morph_row(c, t, form, y, t0):
    tw, th, gap = 225, 340, 20
    with fade(T(t, t0)):
        pic(c, f"{DAY}/morph/bases/bellina.jpg", 60, y, tw, th)
        mono(c, "real photo", 60, y + th + 34, 24, CREAM)
    for k, kk in enumerate((0, 2, 4)):
        x = 60 + (k + 1) * (tw + gap)
        with fade(T(t, t0 + 0.7 + 0.6 * k, 0.6)):
            pic(c, f"{MORPH}/bellina_{form}_{kk}.png", x, y, tw, th)
            gen_tag(c, x, y)
            brackets(c, x - 6, y - 6, tw + 12, th + 12, TAN, 0.8)
            mono(c, ["0× (redraw)", "2× push", "4× push"][k], x, y + th + 34, 24, TAN)


def s7(c, t):
    with fade(T(t, 0.15)):
        title(c, "Coda: an image generator", size=54)
    with fade(T(t, 0.5)):
        sans(c, "Illustration, not a test: push a photo the way", 60, 215, 28)
        sans(c, "coerulea purpurata photos differ, in the generator’s", 60, 253, 28)
        sans(c, "own image features (not OrchidCLIP).", 60, 291, 28)
    morph_row(c, t, "coerulea", 340, 1.1)
    with fade(T(t, 1.1)):
        credit(c, "Base photo: Motohiro Sunouchi, Flickr (CC BY 2.0);", 1215)
        credit(c, "modified by SDXL + IP-Adapter, one seed.", 1243)
    with fade(T(t, 3.8)):
        sans(c, "Phal. bellina: lip blue-black, petals lavender.", 60, 820, 30, CREAM, tf=SANS_SB)
    with fade(T(t, 4.3)):
        sans(c, "1× ≈ the average real gap; 2× and 4× overshoot it.", 60, 870, 28, DIMT)


def s8(c, t):
    with fade(T(t, 0.15)):
        title(c, "Coerulea push on 11 orchids")
    with fade(T(t, 0.5)):
        sans(c, "AI-generated, not a test. Left: AI redraw · right: 3× push.", 60, 215, 28)
    cols, tw, th, gx, gy = 4, 225, 250, 22, 56
    for k, b in enumerate(B.BASES):
        x, y = 60 + (k % cols) * (tw + gx), 250 + (k // cols) * (th + gy)
        h = tw // 2
        with fade(T(t, 0.8 + 0.15 * k)):
            pic(c, f"{MORPH}/{b}_coerulea_0.png", x, y, h, th, 0.5)
            nm = B.BASE_SP.get(b, f"C. {b}")
            _text(c, nm, x, y + th + 30, 24 if len(nm) < 15 else 20, MONO, MINT, 1, "left", count=False)
        u = E(t, 1.3 + 0.15 * k, 1.9 + 0.15 * k)  # right half wipes in left → right
        if u > 0:
            c.save()
            c.clipRect(skia.Rect.MakeXYWH(x + h, y, (tw - h) * u, th))
            pic(c, f"{MORPH}/{b}_coerulea_3.png", x + h, y, tw - h, th, 0.5)
            c.restore()
            c.drawLine(x + h, y, x + h, y + th, paint(BG, 1, 2))
    with fade(T(t, 0.8)):
        credit(c, "Bases: Sunouchi, involuntarius, LennyWorthington, espinheira, Culbert (CC BY / BY-SA 2.0,", 1215)
        credit(c, "Flickr); Smithsonian Gardens (CC0). Modified by SDXL. These images: CC BY-SA 4.0.", 1243)


def s9(c, t):
    with fade(T(t, 0.15)):
        title(c, "A sanguinea Phalaenopsis?")
    with fade(T(t, 0.5)):
        sans(c, "Same push, toward sanguinea photos:", 60, 215, 28)
    morph_row(c, t, "sanguinea", 270, 0.8)
    with fade(T(t, 0.8)):
        credit(c, "Base photo: Motohiro Sunouchi, Flickr (CC BY 2.0); modified by SDXL + IP-Adapter.")
    with fade(T(t, 3.4)):
        sans(c, "Mostly it just turns magenta.", 60, 770, 34, CREAM, tf=SANS_SB)
    with fade(T(t, 4.0)):
        sans(c, "No other species here is labeled sanguinea,", 60, 840, 30, DIMT)
        sans(c, "so that name can’t be tested.", 60, 880, 30, DIMT)


def s10(c, t):
    with fade(T(t, 0.15)):
        title(c, "Code, data and full credits", 520, 54)
    with fade(T(t, 0.5)):
        sans(c, "github.com/musharna/advent-of-claude-science", 60, 600, 32, MINT, tf=SANS_SB)
        sans(c, "Model: OrchidCLIP, fine-tuned from BioCLIP 2 and 2.5.", 60, 680, 28, DIMT)
        sans(c, "Video and images: CC BY-SA 4.0.", 60, 725, 28, DIMT)


# (scene, time its last element finishes appearing)
BUILT = {s1: 2.95, s2: 5.65, s3: 4.85, s4: 5.25, s5: 7.25, s6: 4.85, s7: 4.75, s8: 3.4, s9: 4.45, s10: 0.95}
# CUT=A: result only (coda scenes become reply-post stills); CUT=B: result + coerulea and sanguinea coda
CUT = os.environ.get("CUT", "A")
ORDER = {"A": [s1, s2, s3, s5, s6, s10], "B": [s1, s2, s3, s5, s6, s7, s9, s10]}[CUT]
SCENES = [(f, BUILT[f]) for f in ORDER]
MID = {s6, s10}  # titles mid-page: no pre-draw before the cut, or they land on the outgoing scene
XF = 0.45  # outgoing body fades over the last XF s (its title over the first 0.2 s of that)
PRE = 0.25  # incoming scene starts drawing PRE s before the cut
LEAD = 0.4  # scene clock at its own start (its title starts at 0.15, i.e. PRE s before the cut)


def words(fn):
    WORDS[0] = 0
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        fn(c, 99.0)
    return WORDS[0]


def durations():
    """Scene length: >= 0.3 s per must-read word on screen, and >= 1.8 s after the last element appears."""
    out = []
    for fn, built in SCENES:
        n = words(fn)
        out.append(
            round(max(built + 1.8, 0.3 * n + 0.5) + XF, 2)
        )
    return out


DUR = durations()
START = np.concatenate([[0], np.cumsum(DUR)])
TOTAL = float(START[-1]) + 0.5  # end card holds; last 0.5 s fades nothing


def draw(c, t):
    ground(c)
    last = len(SCENES) - 1
    for j, (fn, _) in enumerate(SCENES):
        a = START[j] - (0.0 if j == 0 or fn in MID else PRE)
        if t < a or (j < last and t >= START[j + 1]):
            continue
        tau = t - START[j] + (LEAD if j else 2.0)  # scene 1 already shows its title and photos on frame 0
        if j < last:
            e = t - START[j + 1]  # < 0 before this scene's end
            body, TA[0] = 1 - E(e, -XF, 0), 1 - E(e, -XF, -XF + 0.2)
        else:
            body = 1.0
        with fade(body):
            fn(c, tau)
        TA[0] = 1.0


if __name__ == "__main__":
    for (fn, built), d in zip(SCENES, DUR):
        print(f"{fn.__name__}: {words(fn)} words, built {built} s, dur {d} s")
    print("total", round(TOTAL, 2), "s")
    S.HERE = os.path.dirname(os.path.abspath(__file__))
    stills = [float(a) for a in sys.argv[1:]]
    S.PAPER = BG
    if os.environ.get("REPLY"):  # coda scenes as reply-post stills
        for fn in (s7, s8, s9):
            arr = np.zeros((H, W, 4), np.uint8)
            with skia.Surface(arr) as c:
                ground(c)
                fn(c, 99.0)
            from PIL import Image
            Image.fromarray(arr[..., :3].copy()).save(f"reply_{fn.__name__}.png")
        sys.exit(0)
    S.write(draw, TOTAL, "day20.mp4" if CUT == "A" else f"day20_{CUT}.mp4", stills or None)
