# Post figure 1: per mimic, an example mimic and real-thing photo, and the share of mimic photos four models call
# the imitated thing (relatives' share below). Input: panel/results/rates.csv, panel/examples.csv, panel/photos/.
# Output: figures/panel.png. Usage: python fig_panel.py
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s)
INK, MUTED, BG, ORANGE, GRID = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (225, 223, 216),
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
    ("coral_mimic", "Coral snake mimics", "a coral snake"),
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


W, H, top, step, ts = 1800, 1720, 330, 205, 170
im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (60, 45), "Do AI models fall for other mimics?", font=F("SemiBold", 62), fill=INK
)
dr.text(
    (60, 130),
    "Share of each mimic's photos a model calls the thing it imitates.",
    font=F("Regular", 36),
    fill=MUTED,
)
dr.text(
    (60, 178),
    "Small numbers: the same model on close relatives that don't mimic.",
    font=F("Regular", 36),
    fill=MUTED,
)
cx = [990 + 225 * j for j in range(4)]
for x, (_, name) in zip(cx, MODELS):
    dr.text((x, top - 45), name, font=F("SemiBold", 34), fill=INK, anchor="mm")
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
        ok = r.verdict == "PASS"
        dr.text(
            (x, y + 70),
            pct(r.mimic_rate),
            font=F("SemiBold", 56),
            fill=ORANGE if ok else MUTED,
            anchor="mm",
        )
        dr.text(
            (x, y + 128),
            "relatives " + pct(r.relative),
            font=F("Regular", 26),
            fill=MUTED,
            anchor="mm",
        )
fy = top + 6 * step + 10
dr.text(
    (60, fy),
    "Left photo: the mimic. Right: what it imitates.",
    font=F("Regular", 30),
    fill=MUTED,
)
dr.text(
    (60, fy + 45),
    "Orange: clearly above the relatives (lower end of the 95% CI over 2x, set before the test), even if rare.",
    font=F("Regular", 30),
    fill=MUTED,
)
dr.text(
    (60, fy + 90),
    "Photos of the real thing are called 80 to 100% by every model.",
    font=F("Regular", 30),
    fill=MUTED,
)
im.save("figures/panel.png")
