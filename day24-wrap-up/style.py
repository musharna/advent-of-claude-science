"""Drawing helpers for the video (skia-python): fonts, easing, text and an ffmpeg writer."""

import multiprocessing as mp
import os
import subprocess

import numpy as np
import skia
from PIL import Image

W, H, FPS = 1080, 1350, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
PAPER = (251, 250, 247)
SERIF_I = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Fraunces-Italic-Title.ttf"))
SANS = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Inter-Regular.ttf"))
SANS_SB = skia.Typeface.MakeFromFile(os.path.join(FONTS, "Inter-SemiBold.ttf"))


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


def text(c, s, x, y, size, tf, col, a, align="left"):
    """Draw s with its baseline at y. Returns the width."""
    if a <= 0.003:
        return 0
    f = font(tf, size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    c.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    return w


def sk(a):
    a = np.ascontiguousarray(a.astype(np.uint8))
    return skia.Image.fromarray(a, colorType=skia.ColorType.kRGBA_8888_ColorType)


def dot(c, x, y, r, col, a):
    c.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Color4f=C(col, a)))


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
            Image.fromarray(frame(draw, s)).save(os.path.join(HERE, "stills", f"{out[:-4]}_{s:05.2f}.png"))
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
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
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
