"""Drawing kit for the explainer: 1080x1920 canvas, colors, Inter + IBM Plex Mono (media/fonts, SIL OFL), text,
photo/grid/arrow/chip/star helpers, PNG save and an ffmpeg H.264 encoder. Needs skia-python, numpy, ffmpeg."""

import os
import subprocess
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
BG, INK, DIM, SOFT = 0xFF080A0F, 0xFFECEFF5, 0xFF8A93A6, 0xFFC4CBD8
AMBER, TRACK, GRAY = 0xFFF2A93B, 0xFF1A1F29, 0xFF59606E
XR, YB = (
    960,
    1560,
)  # text stays left of XR (phone buttons) and its baselines above YB (caption zone)

# form keys (scripts/label.py) -> names on screen, and colors for the 8 graded forms (others gray)
NAME = {
    "alba": "alba",
    "semialba": "semi-alba",
    "carnea": "carnea",
    "slate": "coerulea",
    "roxo": "schusteriana",
    "sanguinea": "sanguinea",
    "russelliana": "russelliana",
    "rubra": "rubra",
    "roxobispo": "roxo-bispo",
    "suave": "suave",
    "tipo": "typical",
    "vinicolor": "vinicolor",
}
COL = {
    "alba": 0xFFF4F1EA,
    "semialba": 0xFFE27AC0,
    "carnea": 0xFFF3B79B,
    "russelliana": 0xFFC4B0FF,
    "slate": 0xFF5F86D6,
    "roxo": 0xFF8E55C9,
    "rubra": 0xFFF08A3C,
    "sanguinea": 0xFFE0566A,
}


def ncol(k):
    return COL.get(k, GRAY)


_VF = skia.Typeface.MakeFromFile(os.path.join(HERE, "fonts", "Inter-VF.ttf"))
_MONO = {
    w: skia.Typeface.MakeFromFile(os.path.join(HERE, "fonts", f"IBMPlexMono-{n}.ttf"))
    for w, n in ((400, "Regular"), (500, "Medium"))
}
assert _VF is not None and None not in _MONO.values(), "fonts missing in media/fonts"
_cache = {}


def _tag(s):
    return (ord(s[0]) << 24) | (ord(s[1]) << 16) | (ord(s[2]) << 8) | ord(s[3])


def sans(size, wght=400):
    k = (wght, min(32, size))
    if k not in _cache:
        VP = skia.FontArguments.VariationPosition
        a = skia.FontArguments()
        a.setVariationDesignPosition(
            VP(
                VP.Coordinates(
                    [
                        VP.Coordinate(_tag("wght"), float(wght)),
                        VP.Coordinate(_tag("opsz"), float(min(32, size))),
                    ]
                )
            )
        )
        _cache[k] = _VF.makeClone(a)
    f = skia.Font(_cache[k], size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
    return f


def italic(size, wght=650):
    f = sans(size, wght)
    f.setSkewX(-0.18)  # Inter has no italic axis; species names are set oblique
    return f


def mono(size, wght=400):
    f = skia.Font(_MONO[wght], size)
    f.setSubpixel(True)
    return f


def alpha(c, a):
    return (int(max(0, min(1, a)) * 255) << 24) | (c & 0x00FFFFFF)


def P(color, a=1.0, stroke=0, cap=None):
    p = skia.Paint(Color=alpha(color, a), AntiAlias=True)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        if cap:
            p.setStrokeCap(cap)
    return p


def text(c, s, x, y, font, color=INK, align="l", a=1.0):
    if a <= 0:
        return 0
    w = font.measureText(s)
    if align == "r":
        x -= w
    elif align == "c":
        x -= w / 2
    c.drawString(
        s,
        x,
        y,
        font,
        skia.Paint(Color=alpha(color, a * ((color >> 24) & 255) / 255), AntiAlias=True),
    )
    return w


def lines(c, rows, x, y0, dy, font, col, a):
    for k, row in enumerate(rows):
        text(c, row, x, y0 + dy * k, font, col, a=a)


def segs(c, parts, x, y, a=1.0):
    for s_, font, col in parts:
        x += text(c, s_, x, y, font, col, a=a)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def new_surface():
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(BG)
    sh = skia.GradientShader.MakeLinear(
        [(0, 0), (0, H)], [0xFF0C1018, 0xFF07090D, 0xFF0A0D13]
    )
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=sh))
    p = P(0xFFFFFFFF, 0.045)
    for y in range(24, H, 48):
        for x in range(24, W, 48):
            c.drawRect(skia.Rect(x - 1, y - 1, x + 1, y + 1), p)
    return surf, c


def photo(c, img, x, y, w, h, fx=0.5, fy=0.5):
    """img cropped to fill the w x h box around (fx, fy), rounded corners."""
    s = max(w / img.width(), h / img.height())
    sw, sh = w / s, h / s
    sx = min(max(img.width() * fx - sw / 2, 0), img.width() - sw)
    sy = min(max(img.height() * fy - sh / 2, 0), img.height() - sh)
    r = skia.Rect.MakeXYWH(x, y, w, h)
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(r, 14, 14), doAntiAlias=True)
    c.drawImageRect(
        img,
        skia.Rect.MakeXYWH(sx, sy, sw, sh),
        r,
        skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear),
    )
    c.restore()
    c.drawRRect(skia.RRect.MakeRectXY(r, 14, 14), P(0xFFFFFFFF, 0.18, stroke=1))


def zcolor(z):
    """Diverging color for a standardized value: blue below the training average, amber above."""
    t = float(np.clip(z / 2.0, -1, 1))
    lo, mid, hi = (0x4F, 0x86, 0xE8), (0x1A, 0x1F, 0x29), (0xF2, 0xA9, 0x3B)
    a, b = (mid, hi) if t >= 0 else (mid, lo)
    t = abs(t)
    return skia.ColorSetARGB(255, *(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))


def grid(c, z, x, y, w, cols=64):
    """All values as a cols-wide grid of cells, row by row."""
    rows = len(z) // cols
    cw = w / cols
    for i, v in enumerate(z):
        r, q = divmod(i, cols)
        c.drawRect(
            skia.Rect.MakeXYWH(x + q * cw, y + r * cw, cw + 0.3, cw + 0.3), P(zcolor(v))
        )
    c.drawRect(skia.Rect.MakeXYWH(x, y, w, rows * cw), P(0xFFFFFFFF, 0.2, stroke=1))
    return rows * cw


def arrow(c, x0, y0, x1, y1, col=DIM):
    p = P(col, 1, stroke=4, cap=skia.Paint.kRound_Cap)
    c.drawLine(x0, y0, x1, y1, p)
    v = np.array([x1 - x0, y1 - y0], float)
    v /= np.linalg.norm(v)
    n = np.array([-v[1], v[0]])
    for s in (1, -1):
        e = np.array([x1, y1]) - 18 * v + s * 11 * n
        c.drawLine(x1, y1, e[0], e[1], p)


def chip(c, key, x, y, size=36):
    f = sans(size, 600)
    w = f.measureText(NAME[key]) + 2 * 22
    r = skia.RRect.MakeRectXY(
        skia.Rect.MakeXYWH(x, y, w, size + 26), (size + 26) / 2, (size + 26) / 2
    )
    c.drawRRect(r, P(0xFFFFFFFF, 0.08))
    c.drawRRect(r, P(ncol(key), 0.9, stroke=2))
    text(c, NAME[key], x + 22, y + size + 6, f, ncol(key))
    return w


def star(c, x, y, col, r=16):
    path = skia.Path()
    for j in range(10):
        rad = r if j % 2 == 0 else r * 0.45
        t = -np.pi / 2 + j * np.pi / 5
        (path.moveTo if j == 0 else path.lineTo)(
            x + rad * np.cos(t), y + rad * np.sin(t)
        )
    path.close()
    c.drawPath(path, P(col))
    c.drawPath(path, P(0xFF0E1117, 1, stroke=3))


def save(surf, path):
    surf.makeImageSnapshot().save(path, skia.kPNG)


def encode(out, n, frame_at, fps=30):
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
            str(fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            out,
        ],
        stdin=subprocess.PIPE,
    )
    for k in range(n):
        img = frame_at(k / fps).makeImageSnapshot()
        ff.stdin.write(
            img.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType).tobytes()
        )
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed: " + out)
