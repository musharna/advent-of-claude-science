# Shared look and video writer for the Day 8 animation mockups.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import subprocess

import numpy as np
from PIL import Image, ImageFont

D8 = os.path.join(HERE, "..", "..")
F = lambda w, s: ImageFont.truetype(f"{D8}/fonts/Inter-{w}.ttf", s)
INK, MUTED, BG, ORANGE, GRID, PALE, REL = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (225, 223, 216),
    (184, 182, 174),
    (96, 96, 92),
)
FPS = 30
ease = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else 1 - (1 - t) ** 3
fade = lambda c, a: tuple(int(BG[i] + (c[i] - BG[i]) * a) for i in range(3))
pct = lambda v: f"{int(100 * v + 0.5)}%"


def writer(path, w, h):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(FPS),
        ]
        + [
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
            path,
        ],
        stdin=subprocess.PIPE,
    )


def square(path, size):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    c = min(w, h)
    return im.crop(
        ((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c)
    ).resize((size, size), Image.LANCZOS)


def emit(ff, im):
    ff.stdin.write(np.asarray(im).tobytes())
