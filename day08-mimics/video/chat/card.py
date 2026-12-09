# Chat-style results cards shared by the Day 8 video (combo.py) and the post figures (figs.py).
# results_card: six mimics x four models, share of mimic photos called the thing imitated, vs relatives.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

from logos import COLOR, logo

D8 = os.path.join(HERE, "..", "..")
F = lambda w, s: ImageFont.truetype(f"{D8}/fonts/Inter-{w}.ttf", int(s))
INK, MUTED, ORANGE, CARD, LINE = (
    (20, 20, 20),
    (140, 140, 140),
    (232, 106, 18),
    (255, 255, 255),
    (232, 232, 232),
)
MODELS = [(n, k, COLOR[n]) for n, k in (("SAM 3", "sam3"), ("Qwen2.5-VL", "qwen"), ("BioCLIP 2", "bioclip2"), ("CLIP", "clip_l14"))]
ROWS = [
    ("ant_spider", "Ant-mimic spider", "ant"),
    ("clearwing", "Clearwing moth", "wasp"),
    ("coral_mimic", "Coral snake mimic", "coral snake"),
    ("orchid_mantis", "Orchid mantis", "flower"),
    ("dracula", "Dracula orchid", "mushroom"),
    ("owl_butterfly", "Owl butterfly", "owl"),
]
R = pd.read_csv(f"{D8}/panel/results/rates.csv").set_index(["mimic", "model"])
EX = pd.read_csv(f"{D8}/panel/examples.csv").set_index(["mimic", "role"])
pct = lambda v: f"{int(100 * v + 0.5)}%"
ease = lambda t: 0.0 if t <= 0 else 1.0 if t >= 1 else 1 - (1 - t) ** 3


def disc(path, d):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    c = min(w, h)
    im = im.crop(
        ((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c)
    ).resize((d * 3, d * 3), Image.LANCZOS)
    m = Image.new("L", (d * 3, d * 3), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d * 3, d * 3], fill=255)
    return im.resize((d, d), Image.LANCZOS), m.resize((d, d), Image.LANCZOS)


def avatar(dr, cx, cy, r, name, col, k):
    im, m = logo(name, int(2 * r))
    dr._image.paste(im, (int(cx - r), int(cy - r)), m)


def results_card(im, x0, y0, k=1.0, t=99.0):
    """Draw the card with top-left (x0, y0), width 980k; t = seconds since the card appeared (animation)."""
    dr = ImageDraw.Draw(im)
    w, h = 980 * k, 1440 * k
    dr.rounded_rectangle([x0, y0, x0 + w, y0 + h], 40 * k, fill=CARD)
    X = lambda v: x0 + v * k
    Y = lambda v: y0 + v * k
    dr.text(
        (X(50), Y(50)), "Same test, every photo", font=F("SemiBold", 52 * k), fill=INK
    )
    dr.text(
        (X(50), Y(122)),
        "Share of mimic photos each AI called the thing imitated",
        font=F("Regular", 28 * k),
        fill=MUTED,
    )
    cols = [X(500 + j * 128) for j in range(4)]
    for (name, _, col), cx in zip(MODELS, cols):
        avatar(dr, cx, Y(215), 30 * k, name, col, k)
        dr.text(
            (cx, Y(258)),
            name.split("2.5")[0].split(" 2")[0],
            font=F("SemiBold", 20 * k),
            fill=col,
            anchor="ma",
        )
    for i, (key, name, word) in enumerate(ROWS):
        a = ease((t - 0.4 - 0.45 * i) / 0.4)
        if a <= 0:
            continue
        yy = Y(320 + i * 160)
        dr.line(
            [X(40), yy - 14 * k, X(940), yy - 14 * k],
            fill=LINE,
            width=max(1, int(2 * k)),
        )
        p, m = disc(f"{D8}/panel/" + EX.file[key, "mimic"], int(96 * k))
        im.paste(p, (int(X(50)), int(yy + 12 * k)), m)
        dr.text((X(166), yy + 30 * k), name, font=F("SemiBold", 32 * k), fill=INK)
        dr.text(
            (X(166), yy + 76 * k),
            f"called “{word}”?",
            font=F("Regular", 26 * k),
            fill=MUTED,
        )
        for (mname, mk, col), cx in zip(MODELS, cols):
            r = R.loc[(key, mk)]
            g = ease((t - 0.6 - 0.45 * i) / 0.8)
            hit = r.verdict == "PASS"
            dr.text(
                (cx, yy + 22 * k),
                pct(r.mimic_rate * g),
                font=F("SemiBold", 42 * k),
                fill=ORANGE if hit else INK,
                anchor="ma",
            )
            dr.text(
                (cx, yy + 78 * k),
                f"vs {pct(r.relative)}",
                font=F("Regular", 24 * k),
                fill=MUTED,
                anchor="ma",
            )
    a2 = ease((t - 3.6) / 0.5)
    fc = lambda c: tuple(int(255 + (v - 255) * a2) for v in c)
    yy = Y(320 + 6 * 160 + 10)
    dr.text(
        (X(50), yy),
        "Orange: over 2× the rate for ordinary relatives (“vs”),",
        font=F("SemiBold", 28 * k),
        fill=fc(INK),
    )
    dr.text(
        (X(50), yy + 40 * k),
        "95% CI low end; bar set before any photo was fetched.",
        font=F("SemiBold", 28 * k),
        fill=fc(INK),
    )
    dr.text(
        (X(50), yy + 88 * k),
        "Every model calls the real thing 80 to 100%. 36 to 160 photos per group.",
        font=F("Regular", 24 * k),
        fill=fc(MUTED),
    )
    return h
