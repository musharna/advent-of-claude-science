# Post figure 1: per mimic, an example mimic and real-thing photo, and as bars the share of mimic photos four
# models call the imitated thing, next to the share for close relatives that don't mimic. BioCLIP 2's passes are gray:
# none stands once every animal's own name is on the list (../day18-correction/panel8/).
# Input: panel/results/rates.csv, panel/examples.csv, panel/photos/. Output: figures/panel.png.
# Usage: python fig_panel.py
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s)
INK, MUTED, BG, ORANGE, GRID, PALE, REL = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (225, 223, 216),
    (184, 182, 174),
    (96, 96, 92),
)
MODELS = [
    ("sam3", "SAM 3"),
    ("qwen", "Qwen2.5-VL"),
    ("bioclip2", "BioCLIP 2"),
    ("clip_l14", "CLIP"),
]
ROWS = [
    ("ant_spider", "Ant-mimic spider", "an ant"),
    ("clearwing", "Clearwing moth", "a wasp"),
    ("coral_mimic", "Coral snake mimic", "a coral snake"),
    ("orchid_mantis", "Orchid mantis", "a flower"),
    ("dracula", "Dracula orchid", "a mushroom"),
    ("owl_butterfly", "Owl butterfly", "an owl"),
]
pct = lambda v: f"{int(100 * v + 0.5)}%"  # half up: 0.025 -> 3%
R = pd.read_csv("panel/results/rates.csv").set_index(["mimic", "model"])
X = pd.read_csv("panel/examples.csv").set_index(["mimic", "role"])


def thumb(f, s):
    im = Image.open("panel/" + f).convert("RGB")
    w, h = im.size
    c = min(w, h)
    return im.crop(
        ((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c)
    ).resize((s, s))


def bars(x, y, mimic, rel, color, bw=190):
    """Thick bar: mimic photos; thin dark bar under it: relatives. Both on a 0-100% track."""
    dr.rounded_rectangle([x, y, x + bw, y + 22], 4, fill=GRID)
    if mimic > 0:
        dr.rounded_rectangle([x, y, x + max(bw * mimic, 8), y + 22], 4, fill=color)
    if rel > 0:
        dr.rectangle([x, y + 30, x + max(bw * rel, 3), y + 38], fill=REL)


W, H, top, step, ts = 1800, 1810, 360, 205, 170
cx = [970 + 225 * j for j in range(4)]
im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (60, 45), "Which mimics fool AI models?", font=F("SemiBold", 62), fill=INK
)
dr.text(
    (60, 130),
    "Share of each mimic's photos a model calls the thing it imitates.",
    font=F("Regular", 36),
    fill=MUTED,
)
# legend
lx, ly = 60, 200
dr.rounded_rectangle([lx, ly, lx + 33, ly + 22], 4, fill=ORANGE)
dr.rounded_rectangle([lx + 37, ly, lx + 70, ly + 22], 4, fill=PALE)
dr.text(
    (lx + 85, ly + 11), "mimic photos", font=F("Regular", 30), fill=MUTED, anchor="lm"
)
lx += 85 + dr.textlength("mimic photos", font=F("Regular", 30)) + 50
dr.rectangle([lx, ly + 7, lx + 70, ly + 15], fill=REL)
dr.text(
    (lx + 85, ly + 11),
    "close relatives that don't mimic",
    font=F("Regular", 30),
    fill=MUTED,
    anchor="lm",
)
for x, (_, name) in zip(cx, MODELS):
    dr.text((x, top - 45), name, font=F("SemiBold", 34), fill=INK, anchor="mm")
for j, lab in enumerate(("mimic", "the real thing")):
    dr.text(
        (60 + j * (ts + 12) + ts / 2, top - 45),
        lab,
        font=F("Regular", 26),
        fill=MUTED,
        anchor="mm",
    )
for i, (key, name, word) in enumerate(ROWS):
    y = top + i * step
    if i:
        dr.line([60, y - 18, W - 60, y - 18], fill=GRID, width=2)
    for j, role in enumerate(("mimic", "target")):
        im.paste(thumb(X.file[key, role], ts), (60 + j * (ts + 12), y + 2))
    dr.text((440, y + 62), name, font=F("SemiBold", 40), fill=INK, anchor="lm")
    dr.text(
        (440, y + 112),
        "looks like " + word,
        font=F("Regular", 30),
        fill=MUTED,
        anchor="lm",
    )
    for x, (m, _) in zip(cx, MODELS):
        r = R.loc[(key, m)]
        ok = r.verdict == "PASS" and m != "bioclip2"
        dr.text(
            (x, y + 50),
            pct(r.mimic_rate),
            font=F("SemiBold", 54),
            fill=ORANGE if ok else MUTED,
            anchor="mm",
        )
        bars(x - 95, y + 92, r.mimic_rate, r.relative, ORANGE if ok else PALE)
        dr.text(
            (x, y + 150),
            "relatives " + pct(r.relative),
            font=F("Regular", 24),
            fill=MUTED,
            anchor="mm",
        )
fy = top + 6 * step + 10
dr.text(
    (60, fy),
    "Orange: called the imitated thing over twice as often as relatives (lower end of the 95% CI; rule set in advance).",
    font=F("Regular", 30),
    fill=MUTED,
)
dr.text(
    (60, fy + 45),
    "With every animal's own name on the list (Day 18), CLIP's top three still pass, at 31 to 40%; BioCLIP 2's four passes",
    font=F("Regular", 30),
    fill=MUTED,
)
dr.text(
    (60, fy + 90),
    "fall, so they are gray. SAM 3's owl butterfly pass is 5 of 120 photos: read it as no effect.",
    font=F("Regular", 30),
    fill=MUTED,
)
dr.text(
    (60, fy + 135),
    "36 to 120 photos per mimic, about 160 per relative group. Real-thing photos: 80 to 100% for every model.",
    font=F("Regular", 30),
    fill=MUTED,
)
im.save("figures/panel.png")
