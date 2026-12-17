"""Drawing helpers for the Day 19 animation (skia-python): fonts, easing, text, photo loading and an ffmpeg
writer. Imported by day19.py."""

import multiprocessing as mp
import os
import subprocess

import numpy as np
import skia
from PIL import Image

W, H, FPS = 1080, 1350, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
BULK = "/mnt/c/advent-bulk/purpurata"
PAPER, INK, DIM, RULE = (251, 250, 247), (27, 27, 27), (110, 110, 110), (226, 222, 214)
BLUE, ORANGE, GREY = (63, 111, 181), (201, 102, 43), (138, 138, 138)
SERIF_I = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Fraunces-Italic-Title.ttf"))
SANS = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Inter-Regular.ttf"))
SANS_SB = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Inter-SemiBold.ttf"))
SANS_B = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Inter-Display-Bold.ttf"))
CJK = skia.Typeface.MakeFromFile(
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
)
GA = {
    "Cattleya": "C.",
    "Phalaenopsis": "Phal.",
    "Paphiopedilum": "Paph.",
    "Phragmipedium": "Phrag.",
    "Laelia": "L.",
    "Lycaste": "Lyc.",
    "Encyclia": "E.",
    "Epidendrum": "Epi.",
    "Dendrobium": "Den.",
    "Vanda": "V.",
    "Masdevallia": "Masd.",
    "Bifrenaria": "Bif.",
    "Guarianthe": "Gur.",
    "Rhynchostylis": "Rhy.",
    "Stanhopea": "Stan.",
}


def ab(species):
    g, rest = species.split(" ", 1)
    return f"{GA[g]} {rest}"


def E(t, a, b):
    """Smootherstep from 0 at time a to 1 at time b."""
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def C(rgb, a=1.0):
    return skia.Color4f(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, max(0.0, min(1.0, a)))


def font(tf, size):
    f = skia.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def width(s, size, tf):
    return font(tf, size).measureText(s)


def text(c, s, x, y, size, tf, col, a, align="left"):
    """Draw s with its baseline at y; CJK runs fall back to a CJK font. Returns the width."""
    if a <= 0.003:
        return 0
    runs, cur, cjk = [], "", None
    for ch in s:
        k = "\u3400" <= ch <= "\u9fff"
        if cjk is not None and k != cjk:
            runs.append((cur, cjk))
            cur = ""
        cur, cjk = cur + ch, k
    runs.append((cur, cjk))
    fonts = [font(CJK if k else tf, size) for _, k in runs]
    w = sum(f.measureText(r) for (r, _), f in zip(runs, fonts))
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    p = skia.Paint(AntiAlias=True, Color4f=C(col, a))
    for (r, _), f in zip(runs, fonts):
        c.drawString(r, x0, y, f, p)
        x0 += f.measureText(r)
    return w


def sk(a):
    a = np.ascontiguousarray(a.astype(np.uint8))
    return skia.Image.fromarray(a, colorType=skia.ColorType.kRGBA_8888_ColorType)


def photo(path, w, h, fx=0.5, fy=0.5, scale=1.0):
    """Cover-crop a photo to w x h around (fx, fy); scale > 1 zooms in."""
    im = Image.open(path).convert("RGB")
    s = max(w / im.width, h / im.height) * scale
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(round(im.width * fx - w / 2), 0), im.width - w)
    y = min(max(round(im.height * fy - h / 2), 0), im.height - h)
    a = np.asarray(im.crop((x, y, x + w, y + h)))
    return sk(np.dstack([a, np.full((h, w), 255, np.uint8)]))


def rrect(c, x, y, w, h, r, col, a):
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r),
        skia.Paint(AntiAlias=True, Color4f=C(col, a)),
    )


def dot(c, x, y, r, col, a):
    c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color4f=C(col, a)))


def line(c, x0, y0, x1, y1, col, a, w=2.0):
    c.drawLine(
        x0, y0, x1, y1, skia.Paint(AntiAlias=True, Color4f=C(col, a), StrokeWidth=w)
    )


def footer(c, a):
    text(
        c,
        "Advent of Claude Science · Day 19",
        W / 2,
        H - 34,
        24,
        SANS_SB,
        DIM,
        a,
        "center",
    )


def frame(draw, t):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(PAPER))
        draw(c, t)
    return arr[..., :3].copy()


_DRAW = None


def _job(i):
    return frame(_DRAW, i / FPS).tobytes()


def write(draw, seconds, out, stills=None):
    """Render draw(c, t) to out (H.264, 1080x1350, 30 fps); with stills, save those times as PNGs instead."""
    global _DRAW
    _DRAW = draw
    if stills:
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for s in stills:
            Image.fromarray(frame(draw, s)).save(
                os.path.join(HERE, "stills", f"{out[:-4]}_{s:05.2f}.png")
            )
        return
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
            os.path.join(HERE, out),
        ],
        stdin=subprocess.PIPE,
    )
    with mp.get_context("fork").Pool(5) as pool:
        for b in pool.imap(_job, range(int(seconds * FPS)), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print("wrote", out, seconds, "s")
