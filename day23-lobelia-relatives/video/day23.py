"""Day 23 video: do Lobelia species that are close by DNA look alike? A guess, then a wreath of 24 species ordered by DNA.
In: pieces.npz, tree.json (prep.py). Run: python day23.py [t ...]   (with times in seconds, saves those frames to stills/ instead)"""
import json, math, os, sys
import numpy as np, skia
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import style as S
from style import SANS, SANS_SB, SERIF_I, E, C
W, H = S.W, S.H
S.PAPER = BG = (15, 40, 32)
CREAM, SOFT, GOLD, RED = (241, 235, 219), (160, 182, 168), (233, 186, 90), (238, 122, 92)
P = dict(np.load(os.path.join(HERE, 'pieces.npz'))); J = json.load(open(os.path.join(HERE, 'tree.json'))); ORDER, CL = J['order'], J['closest']; N = len(ORDER)
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear); MASK = {}
def mask(sp):
    if sp not in MASK:
        a = P[sp]; MASK[sp] = skia.Image.fromarray(np.ascontiguousarray(np.repeat(a[..., None], 4, 2)), colorType=skia.ColorType.kRGBA_8888_ColorType)   # premultiplied white
    return MASK[sp]
def plant(c, sp, x, y, h, col, a=1.0, ang=0.0, grow=1.0, thick=0.0):
    """outline of sp with its base at x, y, h pixels tall, turned by ang degrees; grow < 1 shows it from the base up"""
    if a <= .003 or grow <= .003: return
    im = mask(sp); k = h / im.height(); bx = float(P[sp + '_base'][0]); c.save(); c.translate(x, y); c.rotate(ang); c.scale(k, k); c.translate(-bx, -im.height())
    if grow < 1: c.clipRect(skia.Rect.MakeLTRB(-600, im.height() * (1 - grow), im.width() + 600, im.height() + 5), skia.ClipOp.kIntersect, True)
    p = skia.Paint(AntiAlias=True, ColorFilter=skia.ColorFilters.Blend(S.C(col, 1).toColor(), skia.BlendMode.kSrcIn)); d = thick / k     # thick is in screen pixels
    c.saveLayerAlpha(None, int(round(255 * min(a, 1)))); c.drawImage(im, 0, 0, SMOOTH, p)
    for i in range(8 if thick else 0): c.drawImage(im, d * math.cos(i * math.pi / 4), d * math.sin(i * math.pi / 4), SMOOTH, p)
    c.restore(); c.restore()
def text(c, s, x, y, size, tf=SANS, col=CREAM, a=1.0, align='left'): return S.text(c, s, x, y, size, tf, col, a, align)
def lines(c, L, x, y, size, lead, tf=SANS, col=CREAM, a=1.0, align='left'):
    for i, s in enumerate(L): text(c, s, x, y + i * lead, size, tf, col, a, align)
CX, CY, R0, PH = 540, 712, 292, 208
BASE, CM, DEEP = 935, 5.05, 235                            # the row: ground line, pixels per cm, depth of the tree below it
TH = [math.radians(90 + 360 * (i + .5) / N) for i in range(N)]; AT = {s: i for i, s in enumerate(ORDER)}; TALL = set(J['branch'])
def pol(r, th): return CX + r * math.cos(th), CY + r * math.sin(th)
def tree_paths():
    """branches as (radius, radius, angle) spokes and (radius, angle, angle) arcs, in shares of the ring radius"""
    out = []; top = J['top']; rad = lambda h: .09 + .86 * (1 - (h / top) ** .8)
    def go(t):
        if 'leaf' in t: return TH[AT[t['leaf']]], .95, t['leaf'] in TALL
        r = rad(t['h']); K = [go(k) for k in t['kids']]; a = [k[0] for k in K]; tall = all(k[2] for k in K)
        for th, rk, tl in K: out.append(('spoke', r, rk, th, tl))
        out.append(('arc', r, min(a), max(a), tall)); return sum(a) / 2, r, tall
    go(J['tree']); return out
TREE = tree_paths()
def tree(c, g, a, R, gold=0.0):
    """branches appear from the center out"""
    if a <= .003: return
    lim = g * 1.02
    for kind, r, x, y, tl in TREE:
        if r >= lim: continue
        m = gold * tl; col = tuple(SOFT[k] * (1 - m) + GOLD[k] * m for k in range(3)); p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.2 + m, StrokeCap=skia.Paint.kRound_Cap, Color4f=C(col, a))
        if kind == 'spoke': c.drawLine(*pol(r * R, y), *pol(min(x, lim) * R, y), p)
        else: q = r * R; c.drawArc(skia.Rect.MakeLTRB(CX - q, CY - q, CX + q, CY + q), math.degrees(x), math.degrees(y - x), False, p)
def slot(i): return 46 + (i + .5) * 1000 / N
def root_paths():
    out = []; top = J['top']; y = lambda h: BASE + 14 + (DEEP - 14) * (h / top) ** .8
    def go(t):
        if 'leaf' in t: return slot(AT[t['leaf']]), BASE + 14, t['leaf'] in TALL
        K = [go(k) for k in t['kids']]; v = y(t['h']); tall = all(k[2] for k in K); xs = [k[0] for k in K]
        for x, yk, tl in K: out.append((x, yk, x, v, tl))
        out.append((min(xs), v, max(xs), v, tall)); return sum(xs) / 2, v, tall
    go(J['tree']); return out
ROOTS = root_paths()
def roots(c, g, a, gold):
    """the same tree below the ground line, growing downward"""
    if a <= .003: return
    c.save(); c.clipRect(skia.Rect.MakeLTRB(0, BASE, W, BASE + 8 + (DEEP + 10) * g))
    for x0, y0, x1, y1, tl in ROOTS: m = gold * tl; c.drawLine(x0, y0, x1, y1, skia.Paint(AntiAlias=True, StrokeWidth=3.4 + m, StrokeCap=skia.Paint.kRound_Cap, Color4f=C(tuple(SOFT[k] * (1 - m) + GOLD[k] * m for k in range(3)), a)))
    c.restore()
def chord(c, s, t, col, g, a, w=4.0):
    if g <= .003 or a <= .003: return
    x0, y0 = pol(R0 - 16, TH[AT[s]]); x1, y1 = pol(R0 - 16, TH[AT[t]]); sep = abs(AT[s] - AT[t]); sep = min(sep, N - sep); k = max(.08, .62 - .045 * sep); mx, my = CX + ((x0 + x1) / 2 - CX) * k, CY + ((y0 + y1) / 2 - CY) * k
    path = skia.Path(); path.moveTo(x0, y0); n = 40
    for i in range(1, int(n * g) + 1): u = i / n; path.lineTo((1 - u) ** 2 * x0 + 2 * u * (1 - u) * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * u * (1 - u) * my + u * u * y1)
    c.drawPath(path, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, Color4f=C(col, a))); S.dot(c, x0, y0, 6, col, a)
    if g > .98: S.dot(c, x1, y1, 6, col, a)
# ---- times
REV, WR, LK, HT, END = 5.0, 10.8, 15.2, 25.6, 35.6; TOTAL = 43.0
ASK, CAND, TRUE = 'glandulosa', ['kalmii', 'apalachicolensis', 'appendiculata'], 'apalachicolensis'
def mix(a, b, m): return tuple(a[k] * (1 - m) + b[k] * m for k in range(3))
def foot(c, L, a, size=38, col=CREAM, tf=SANS): lines(c, L, 540, 1306 - 50 * (len(L) - 1), size, 50, tf, col, a, 'center')
def title(c, L, a): lines(c, L, 540, 92, 60, 66, SERIF_I, CREAM, a, 'center')
def quiz(c, t):
    a = 1 - E(t, WR - .2, WR + .35); r = E(t, REV, REV + .7); w = 1 - E(t, WR - .4, WR - .05)
    if a <= 0: return
    lines(c, ["Which is this plant’s", 'closest relative: A, B or C?'], 540, 118, 66, 76, SERIF_I, CREAM, w, 'center')
    plant(c, ASK, 185, 1105, 800, CREAM, a); text(c, 'this plant', 185, 1165, 40, SANS_SB, CREAM, w, 'center')
    c.drawLine(345, 330, 345, 1105, skia.Paint(AntiAlias=True, StrokeWidth=2, Color4f=C(SOFT, .5 * a)))
    for i, s in enumerate(CAND):
        x = 465 + i * 222; up = 1 + .28 * math.sin(math.pi * min(max((t - .5 - .35 * i) / .5, 0), 1)); ok = s == TRUE; col = mix(CREAM, GOLD if ok else CREAM, r)
        plant(c, s, x, 1105, 800, col, a * (1 if ok else 1 - .62 * r)); text(c, 'ABC'[i], x, 1165, 44 * up, SANS_SB, col, w * (1 if ok else 1 - .5 * r), 'center')
    if t < REV + .1:
        k = max(0, min(1, (t - 1.4) / (REV - 1.4))); c.drawRect(skia.Rect.MakeXYWH(345, 1235, 390 * (1 - k), 6), skia.Paint(AntiAlias=True, Color4f=C(SOFT, a * E(t, 1.2, 1.6))))
    lines(c, ['B, by its DNA.', 'A only looks closest.'], 540, 1244, 42, 54, SANS, CREAM, w * E(t, REV + .2, REV + .7), 'center')
def row(c, t):
    """the ring opened into a row, each plant grown to its height on the herbarium sheet"""
    gr = E(t, HT + 1.4, HT + 2.0); gold = E(t, HT + 3.0, HT + 3.7)
    for cm in (50, 100): y = BASE - CM * cm; c.drawLine(46, y, 1046, y, skia.Paint(AntiAlias=True, StrokeWidth=1.6, Color4f=C(SOFT, .45 * gr))); text(c, f'{cm} cm', 48, y - 9, 28, SANS, SOFT, gr)
    c.drawLine(46, BASE, 1046, BASE, skia.Paint(AntiAlias=True, StrokeWidth=2, Color4f=C(SOFT, .8 * gr))); roots(c, E(t, HT + 1.4, HT + 2.4), 1, gold)
    a = E(t, HT + 1.4, HT + 1.9) * (1 - E(t, END - .5, END)); title(c, ['Now at the height', 'of the pressed plants'], a); foot(c, ['On these sheets, one branch stands out:', 'typically 68 cm, the others 33 cm.'], a * E(t, HT + 3.2, HT + 3.8))
    lines(c, ['in print, this', 'species reaches', '90 cm'], 850, 262, 27, 33, SANS, SOFT, E(t, HT + 5.2, HT + 5.8))
    a = E(t, END, END + .6); title(c, ['Shape: unclear.', 'Height: maybe a better hint.'], a); lines(c, ["Published heights don’t settle it.", 'One sheet per species: a small test.'], 540, 1228, 38, 48, SANS, CREAM, a * E(t, END + .5, END + 1.0), 'center'); text(c, 'DNA: Godden et al. 2025. Outlines: Jaret Arnold', 540, 1322, 23, SANS, SOFT, a * E(t, END + .5, END + 1.0), 'center')
def wreath(c, t):
    if t < WR - .4: return
    gold = E(t, HT + 3.0, HT + 3.7); one = E(t, LK + .3, LK + .8) * (1 - E(t, HT - .4, HT)); trace = E(t, LK + .3, LK + .8) * (1 - E(t, LK + 2.5, LK + 3.1)); row(c, t)
    for i, s in enumerate(ORDER):
        g = E(t, WR - .35 + .035 * i, WR + .45 + .035 * i); m = gold * (s in TALL) + one * (s in QUIZ); dim = 1 - .6 * trace * (s not in QUIZ); x, y = pol(R0, TH[i])
        u = E(t, HT + .1, HT + 1.4); v = E(t, HT + 1.7 + .02 * i, HT + 2.7 + .02 * i); ang = math.degrees(TH[i]) - 270
        plant(c, s, x + (slot(i) - x) * u, y + (BASE - y) * u, PH + (CM * J['cm'][s] - PH) * v, mix(CREAM, GOLD, m), dim, ang * (1 - u), g, .6)
    tree(c, E(t, WR + .1, WR + 1.8), (1 - .72 * E(t, LK, LK + .8)) * (1 - E(t, HT - .4, HT)), R0)
    a = E(t, WR + .1, WR + .6) * (1 - E(t, LK - .4, LK)); title(c, ['24 species of Lobelia,', 'arranged by DNA'], a); foot(c, ['Close relatives share a branch.'], a * E(t, WR + .9, WR + 1.4))
    a = E(t, LK, LK + .5) * (1 - E(t, HT - .5, HT)); title(c, ['Now link each plant', 'to its look-alike'], a)
    for i, s in enumerate(ORDER):
        if s != ASK: chord(c, s, CL[s]['lookalike'], SOFT, E(t, LK + 2.7 + .06 * i, LK + 3.4 + .06 * i), .8 * (1 - E(t, HT - .4, HT)), 3.4)
    chord(c, ASK, CL[ASK]['lookalike'], GOLD, E(t, LK + .9, LK + 1.9), 1 - E(t, HT - .4, HT), 6)
    for s, l, q in ((CL[ASK]['lookalike'], 'A', 1.4), (TRUE, 'B', .4)):
        th = TH[AT[s]]; x, y = pol(R0 + PH * .5, th); k = 48
        text(c, l, x - k * math.sin(th) * LAB[s], y + k * math.cos(th) * LAB[s] + 12, 40, SANS_SB, GOLD, E(t, LK + q, LK + q + .5) * (1 - E(t, HT - .4, HT)), 'center')
    text(c, 'this plant', 626, 212, 32, SANS_SB, GOLD, one)
    foot(c, ['On average, the closest relative ranks', '8th of 23 in likeness. By chance: 12th.'], a * E(t, LK + 3.4, LK + 3.9))
LAB = {'kalmii': -1.35, 'apalachicolensis': -1}; QUIZ = (ASK, 'kalmii', TRUE)
def draw(c, t): quiz(c, t); wreath(c, t)
if __name__ == '__main__': S.write(draw, TOTAL, 'day23.mp4', [float(x) for x in sys.argv[1:]] or None)
