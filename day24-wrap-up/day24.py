"""Day 24 video: an advent calendar of the 23 days before it, and what a second look did to 16 of their headlines.
In: doors/NN.png, Day 18's scorecard. Run: python day24.py [t ...]   (with times in seconds, saves those frames to stills/ instead)"""
import csv, math, os, sys
import numpy as np, skia
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import style as S
from style import SANS, SANS_SB, SERIF_I, E, C
W, H = S.W, S.H
S.PAPER = NIGHT = (16, 25, 45)
CREAM, SOFT, STAR = (244, 238, 224), (164, 175, 196), (246, 206, 120)
DOOR = [(39, 92, 72), (158, 44, 50), (28, 68, 84)]; ST = {'holds': (120, 205, 150), 'weaker': (243, 186, 96), 'fails': (240, 104, 92)}
SCORE = {int(r['day']): r['status'] for r in csv.DictReader(open(os.path.join(HERE, '..', 'day18-correction', 'audit', 'scorecard.csv')))}
assert [list(SCORE.values()).count(k) for k in ST] == [6, 8, 2]
SMOOTH = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
IMG = {k: skia.Image.open(os.path.join(HERE, 'doors', f'{k:02d}.png')) for k in range(1, 24)}
LINE = skia.Image.open(os.path.join(HERE, 'doors', '16_line.png'))
CW, CH, GAP, X0, Y0 = 236, 166, 12, 50, 158
def cell(k): i = k - 1; return X0 + (i % 4) * (CW + GAP), Y0 + (i // 4) * (CH + GAP), CW, CH
OPEN, DOP = -0.3, .26; RE, F1, F2, F3, LAST = 9.2, 15.6, 22.4, 29.2, 36.0; TOTAL = 43.0
BIG = (60, 330, 960, 710)
FEAT = [(6, F1, F2, 'holds', 'Held', ['The AI model SAM 3 sees insects in bee orchids', 'It does: in 49% of photos, 12% of other orchids'], 'Photo: Ole N., iNaturalist, CC BY, outline added'),
        (2, F2, F3, 'weaker', 'Weaker', ['A model found white forms in 118 orchid species', 'About 63 of them are white or nearly white'], 'Photo: Justin Ponder, iNaturalist, CC BY'),
        (16, F3, LAST, 'fails', 'Fell', ['AI models take stick insects for twigs', 'With their names on the list, 96% right'], 'Photo: Lisa Bennett, iNaturalist, CC BY, outline added')]
CRED = ['Photos, cropped, some marked. CC BY: Justin Ponder, Ole N., Marilynn Miller, Lek Khauv,', 'Wendy McCrady, Pauline Carmel Joy Eje, Piotr Lukasik, Lisa Bennett, Chris Lindorff,',
        'Peter Crowcroft, blumenbiene, Motohiro Sunouchi. CC BY-SA: Lasse Ylianttila,', 'Mollyyyyanders. CC0: Jean-Paul Boerekamps. By day: see the repository']
ASK = [(None, -1, 3.1, '16 got a second check. 10 came out weaker or wrong.'), (6, 3.3, 6.0, 'Does an AI see an insect in this flower?'), (16, 6.2, 9.0, 'Can an AI tell a stick insect from a twig?')]
rng = np.random.default_rng(24); SNOW = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.2, 3.2), rng.uniform(18, 46), rng.uniform(0, 6.3)) for _ in range(70)]
def text(c, s, x, y, size, tf=SANS, col=CREAM, a=1.0, align='left'): return S.text(c, s, x, y, size, tf, col, a, align)
def rr(x, y, w, h, r=14): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
def pic(c, k, b, a, r=14):
    if a <= .003: return
    x, y, w, h = b; im = IMG[k]; c.save(); c.clipRRect(rr(x, y, w, h, r), skia.ClipOp.kIntersect, True)
    s = max(w / im.width(), h / im.height()); iw, ih = im.width() * s, im.height() * s; c.drawImageRect(im, skia.Rect.MakeXYWH(x + (w - iw) / 2, y + (h - ih) / 2, iw, ih), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=a)); c.restore()
def star(c, x, y, r, a, turn=0.0):
    p = skia.Path()
    for i in range(16): q = math.radians(i * 22.5 - 90) + turn; k = r * (1 if i % 4 == 0 else .62 if i % 2 == 0 else .26); (p.moveTo if i == 0 else p.lineTo)(x + k * math.cos(q), y + k * math.sin(q))
    p.close(); c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=C(STAR, a)))
def mark(c, st, x, y, r, a, w):
    """check, wave or cross, so the verdict does not rest on color alone"""
    p = skia.Path()
    if st == 'holds': p.moveTo(x - r, y); p.lineTo(x - .25 * r, y + .7 * r); p.lineTo(x + r, y - .75 * r)
    elif st == 'weaker': p.moveTo(x - r, y + .2 * r); p.cubicTo(x - .45 * r, y - 1.1 * r, x + .45 * r, y + 1.1 * r, x + r, y - .2 * r)
    else: p.moveTo(x - .75 * r, y - .75 * r); p.lineTo(x + .75 * r, y + .75 * r); p.moveTo(x + .75 * r, y - .75 * r); p.lineTo(x - .75 * r, y + .75 * r)
    c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, Color4f=C(ST[st], a)))
def door(c, k, g, a):
    """a door swinging open on its left edge; g = 0 closed, 1 open"""
    if g >= 1 or a <= .003: return
    x, y, w, h = cell(k); f = math.cos(g * math.pi / 2); col = tuple(v * (1 - .45 * g) for v in DOOR[(k + (k - 1) // 4) % 3]); sk = 16 * math.sin(g * math.pi / 2)
    p = skia.Path(); x1 = x + w * f; p.moveTo(x, y); p.lineTo(x1, y - sk); p.lineTo(x1, y + h + sk); p.lineTo(x, y + h); p.close()
    c.drawPath(p, skia.Paint(AntiAlias=True, Color4f=C(col, a), PathEffect=skia.CornerPathEffect.Make(14)))
    if f > .12: c.save(); c.translate(x + w * f / 2, y + h / 2 + 22); c.scale(f, 1); text(c, str(k), 0, 0, 64, SERIF_I, CREAM, a, 'center'); c.restore()
def grid(c, t):
    feat = E(t, F1, F1 + .7) * (1 - E(t, LAST - .3, LAST + .3)); base = (1 - feat) * (1 - E(t, LAST + 1.0, LAST + 1.8)); re = E(t, RE, RE + .8)
    for k in range(1, 25):
        b = cell(k); t0 = OPEN + DOP * (k - 1) if k < 24 else LAST + .1; g = E(t, t0, t0 + .8); st = SCORE.get(k); a = base * (1 if st or k == 24 else 1 - .72 * re)
        if g > 0:
            if k < 24: pic(c, k, b, a)
            else: c.drawRRect(rr(*b), skia.Paint(AntiAlias=True, Color4f=C((36, 50, 84), a))); star(c, b[0] + CW / 2, b[1] + CH / 2, 62, a * (t < LAST + 1.0))
            if k < 24: c.drawRRect(rr(b[0] + 8, b[1] + 8, 46 if k > 9 else 34, 34, 9), skia.Paint(AntiAlias=True, Color4f=C(NIGHT, .82 * a))); text(c, str(k), b[0] + 8 + (23 if k > 9 else 17), b[1] + 33, 23, SANS_SB, CREAM, a, 'center')
        door(c, k, g, base)
        if st:
            o = {'holds': 1.0, 'weaker': 2.2, 'fails': 3.4}[st]; q = E(t, RE + o, RE + o + .6) * base
            if q > 0: c.drawRRect(rr(b[0] + 2, b[1] + 2, CW - 4, CH - 4, 13), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=9, Color4f=C(ST[st], q))); S.dot(c, b[0] + CW - 27, b[1] + 27, 21, NIGHT, q); mark(c, st, b[0] + CW - 27, b[1] + 27, 11, q, 5)
def head(c, t):
    a = 1 - E(t, RE - .5, RE); text(c, '24 days of small science', 540, 78, 68, SERIF_I, CREAM, a, 'center')
    for k, t0, t1, q in ASK:
        v = E(t, t0, t0 + .35) * (1 - E(t, t1 - .3, t1)); text(c, q, 540, 132, 36, SANS, CREAM, v, 'center')
        if k and v > .003: b = cell(k); c.drawRRect(rr(b[0] + 2, b[1] + 2, CW - 4, CH - 4, 13), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=8, Color4f=C((255, 255, 255), v)))
    a = E(t, RE, RE + .6) * (1 - E(t, F1 - .3, F1)); text(c, '16 got a second check', 540, 78, 66, SERIF_I, CREAM, a, 'center')
    for i, (k, s, x) in enumerate((('holds', '6 held', 150), ('weaker', '8 got weaker', 432), ('fails', '2 fell', 822))): v = a * E(t, RE + 1 + 1.2 * i, RE + 1.5 + 1.2 * i); mark(c, k, x, 122, 13, v, 6); text(c, s, x + 28, 135, 38, SANS_SB, ST[k], v)
    a = E(t, .1, .6) * (1 - E(t, F1 + .1, F1 + .5)) + E(t, LAST - .3, LAST + .3) * (1 - E(t, LAST + 1.0, LAST + 1.6))
    for i, l in enumerate(CRED): text(c, l, 540, 1250 + 26 * i, 21, SANS, SOFT, a, 'center')
def features(c, t):
    for k, t0, t1, st, name, L, cr in FEAT:
        first = t0 == F1; u = E(t, t0, t0 + .8) if first else 1.0; a = E(t, t0, t0 + (.3 if first else .6)) * (1 - E(t, t1 - .1, t1 + .5) if t1 < LAST else 1 - E(t, t1 - .4, t1))
        if a <= 0: continue
        b0 = cell(k); b = [b0[i] + (BIG[i] - b0[i]) * u for i in range(4)]; pic(c, k, b, a, 22)
        if k == 16:
            g = a * E(t, t0 + 1.6, t0 + 2.3); c.save(); c.clipRRect(rr(*b, 22), skia.ClipOp.kIntersect, True); r = b[2] / 690; c.drawColor(skia.Color4f(0, 0, 0, .38 * g))
            c.drawImageRect(LINE, skia.Rect.MakeXYWH(b[0], b[1] + (b[3] - 510 * r) / 2, b[2], 510 * r), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=g)); c.restore()
        c.drawRRect(rr(*b, 22), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=9, Color4f=C(ST[st], a)))
        o = 1 - (E(t, t1 - .7, t1 - .35) if t1 == LAST else E(t, t1 - .2, t1 + .1)); v = E(t, t0 + (.6 if first else .3), t0 + (1.1 if first else .8)) * o; q = E(t, t0 + 1.2, t0 + 1.7) * o
        text(c, name, 540, 236, 96, SERIF_I, ST[st], v, 'center'); text(c, f'Day {k}', 540, 128, 34, SANS_SB, SOFT, v, 'center')
        text(c, 'Posted', 540, 1104, 28, SANS_SB, SOFT, v, 'center'); text(c, L[0], 540, 1148, 38, SANS, CREAM, v, 'center')
        text(c, 'Checked', 540, 1208, 28, SANS_SB, ST[st], q, 'center'); text(c, L[1], 540, 1252, 38, SANS_SB, CREAM, q, 'center'); text(c, cr, 540, 1320, 25, SANS, SOFT, E(t, t0 + (.5 if first else .1), t0 + (.8 if first else .35)) * o, 'center')
def close(c, t):
    if t < LAST: return
    u = E(t, LAST + 1.0, LAST + 2.2); a = float(t >= LAST + 1.0); x, y, w, h = cell(24)
    star(c, x + w / 2 + (540 - x - w / 2) * u, y + h / 2 + (330 - y - h / 2) * u, 62 + 88 * u, a, .25 * math.sin(.5 * (t - LAST)) * u); v = E(t, LAST + 1.95, LAST + 2.5)
    text(c, '10 of 16 first answers', 540, 640, 84, SERIF_I, CREAM, v, 'center'); text(c, 'were too strong', 540, 736, 84, SERIF_I, CREAM, v, 'center')
    v = E(t, LAST + 2.4, LAST + 3); text(c, 'Code, data and corrections:', 540, 900, 38, SANS, SOFT, v, 'center'); text(c, 'github.com/musharna/advent-of-claude-science', 540, 960, 38, SANS_SB, STAR, v, 'center')
    text(c, 'Made with Claude Code. Thanks for following along.', 540, 1090, 36, SANS, CREAM, E(t, LAST + 3.0, LAST + 3.6), 'center')
def clear(y, t):
    """how much of a snow dot shows at height y: none behind text"""
    z = [(330, 1350)] + [(0, 330)] if F1 - .3 < t < LAST else [(520, 1130)] if t > LAST + 1 else [(0, 158), (1214, 1350)]
    return min(min(max(max(a - y, y - b) / 30, 0), 1) for a, b in z)
def draw(c, t):
    for x, y, r, v, p in SNOW: q = (y + v * t) % H; S.dot(c, (x + 14 * math.sin(.6 * t + p)) % W, q, r, CREAM, .3 * clear(q, t))
    grid(c, t); head(c, t); features(c, t); close(c, t)
if __name__ == '__main__': S.write(draw, TOTAL, 'day24.mp4', [float(x) for x in sys.argv[1:]] or None)
