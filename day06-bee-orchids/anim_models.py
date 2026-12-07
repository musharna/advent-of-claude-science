# Post 2 clip (9 s, 1440x1080, 30 fps): six models' "insect" rates on the held-out photos; for each model the gray
# dot (other orchids) slides in, then the orange dot (bee orchids) pulls away; models that pass get a check mark.
# Input: results/sam_heldout.txt, results/other_models.txt. Output: video/models.mp4. Usage: python anim_models.py
import os
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

S, W, H, FPS, T_END = 2, 1440, 1080, 30, 9.0
FONT = "fonts/Inter-{}.ttf"
F = lambda w, s: ImageFont.truetype(FONT.format(w), s * S)
INK, MUTED, BG, ORANGE, GRAY, GRID = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (150, 148, 140),
    (225, 223, 216),
)
NAMES = {
    "insect": ("SAM 3", "segmenter, Meta"),
    "bioclip2": ("BioCLIP 2", "image model for biology"),
    "clip_l14": ("CLIP", "image-text model, OpenAI"),
    "qwen": ("Qwen2.5-VL", "chat model, asked yes or no"),
    "owl": ("OWLv2", "object detector, Google"),
    "gdino": ("Grounding DINO", "object detector, flags most orchids"),
}
rows = []
for line in (
    open("results/sam_heldout.txt").readlines()[:1]
    + open("results/other_models.txt").readlines()
):
    m = re.match(
        r"(\w+): ophrys ([\d.]+) \((\d+)/(\d+)\)?.*?control ([\d.]+) \((\d+)/(\d+)",
        line,
    )
    if m and m.group(1) in NAMES:
        lo = re.search(r"\[([\d.]+|nan|inf), ", line).group(1)
        rows.append((m.group(1), float(m.group(2)), float(m.group(5)), float(lo) > 2))
rows.sort(key=lambda r: -r[1])
ease = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else 1 - (1 - t) ** 3
fade = lambda c, a: tuple(int(BG[i] + (c[i] - BG[i]) * a) for i in range(3))
x0, x1, top, step = 590, 1360, 290, 112
X = lambda p: (x0 + (x1 - x0) * p / 0.6) * S
os.makedirs("video", exist_ok=True)
ff = subprocess.Popen(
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
        f"{W}x{H}",
        "-r",
        str(FPS),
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
        "video/models.mp4",
    ],
    stdin=subprocess.PIPE,
)
T_DIM = 0.4 + 0.45 * len(rows) + 1.0  # failing rows recede after the last row lands
for f in range(int(T_END * FPS)):
    t = f / FPS
    im = Image.new("RGB", (W * S, H * S), BG)
    dr = ImageDraw.Draw(im)
    dr.text(
        (60 * S, 40 * S),
        "Six AI models, asked to find an insect",
        font=F("SemiBold", 54),
        fill=INK,
    )
    dr.text(
        (60 * S, 115 * S),
        "Share of 938 new photos called “insect”",
        font=F("Regular", 32),
        fill=MUTED,
    )
    dr.text(
        (60 * S, 160 * S),
        "✓ = over twice the other-orchid rate even at the low end of the 95% CI",
        font=F("SemiBold", 30),
        fill=ORANGE,
    )
    for p in range(0, 61, 20):
        dr.line(
            [X(p / 100), (top - 40) * S, X(p / 100), (top + step * len(rows) - 50) * S],
            fill=GRID,
            width=2 * S,
        )
        dr.text(
            (X(p / 100), (top + step * len(rows) - 35) * S),
            f"{p}%",
            font=F("Regular", 28),
            fill=MUTED,
            anchor="mt",
        )
    dim = 0.55 * ease((t - T_DIM) / 0.6)
    for i, (key, po, pc, ok) in enumerate(rows):
        y = (top + i * step + 10) * S
        name, sub = NAMES[key]
        d = 0.4 + 0.45 * i
        a = ease((t - d) / 0.4) * (1 if ok else 1 - dim)
        if a <= 0:
            continue
        dr.text((60 * S, y - 34 * S), name, font=F("SemiBold", 40), fill=fade(INK, a))
        if ok:
            w = dr.textlength(name, font=F("SemiBold", 40))
            dr.text(
                (60 * S + w + 16 * S, y - 34 * S),
                "✓",
                font=F("SemiBold", 40),
                fill=fade(ORANGE, ease((t - d - 1.25) / 0.3)),
            )
        dr.text((60 * S, y + 14 * S), sub, font=F("Regular", 26), fill=fade(MUTED, a))
        xc = X(pc * ease((t - d) / 0.5))
        xo = X(pc + (po - pc) * ease((t - d - 0.45) / 0.8))
        dr.line([min(xc, xo), y, max(xc, xo), y], fill=fade(GRID, a), width=9 * S)
        dr.ellipse(
            [xc - 17 * S, y - 17 * S, xc + 17 * S, y + 17 * S], fill=fade(GRAY, a)
        )
        bo = ease((t - d - 0.45) / 0.3) * (1 if ok else 1 - dim)
        if bo > 0:
            r = 21 * S
            dr.ellipse([xo - r, y - r, xo + r, y + r], fill=fade(ORANGE, bo))
            lab = ease((t - d - 1.15) / 0.3) * (
                1 if ok else 1 - dim
            )  # number appears once the dot has landed
            if lab > 0:
                right = po >= pc
                dr.text(
                    (xo + (30 * S if right else -30 * S), y),
                    f"{100 * po:.0f}%",
                    font=F("SemiBold", 38),
                    fill=fade(ORANGE, lab),
                    anchor="lm" if right else "rm",
                )
    ly = (H - 70) * S
    dr.ellipse([60 * S, ly - 17 * S, 94 * S, ly + 17 * S], fill=ORANGE)
    dr.text(
        (108 * S, ly),
        "bee orchids (26 species)",
        font=F("SemiBold", 32),
        fill=ORANGE,
        anchor="lm",
    )
    dr.ellipse([560 * S, ly - 15 * S, 590 * S, ly + 15 * S], fill=GRAY)
    dr.text(
        (604 * S, ly),
        "other orchids (10 genera)",
        font=F("SemiBold", 32),
        fill=INK,
        anchor="lm",
    )
    ff.stdin.write(np.asarray(im.resize((W, H), Image.LANCZOS)).tobytes())
ff.stdin.close()
ff.wait()
print("wrote video/models.mp4", ff.returncode)
