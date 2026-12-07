# Post figure 2: share of held-out photos each model calls an insect, bee orchids vs other orchids, with the
# pass/fail verdict. Input: results/sam_heldout.txt, results/other_models.txt. Output: figures/models.png.
# Usage: python fig_models.py
import re

from PIL import Image, ImageDraw, ImageFont

FONT = "fonts/Inter-{}.ttf"
F = lambda w, s: ImageFont.truetype(FONT.format(w), s)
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
    "gdino": ("Grounding DINO", "object detector"),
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
W, H = 1800, 1350
im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (70, 50), "Six AI models, asked to find an insect", font=F("SemiBold", 62), fill=INK
)
dr.text(
    (70, 135),
    "Share of 938 new photos called “insect”. No real insect in 60 SAM 3 hits checked blind.",
    font=F("Regular", 36),
    fill=MUTED,
)
x0, x1, top, step = 720, 1700, 300, 150
for p in range(0, 61, 20):
    x = x0 + (x1 - x0) * p / 60
    dr.line([x, top - 40, x, top + step * len(rows) - 60], fill=GRID, width=2)
    dr.text(
        (x, top + step * len(rows) - 40),
        f"{p}%",
        font=F("Regular", 32),
        fill=MUTED,
        anchor="mt",
    )
for i, (key, po, pc, ok) in enumerate(rows):
    y = top + i * step + 20
    name, sub = NAMES[key]
    dr.text((70, y - 38), name, font=F("SemiBold", 46), fill=INK)
    dr.text(
        (70, y + 16),
        (sub + "  · flags most orchids") if po < pc else sub + ("" if ok else "  · not clearly above"),
        font=F("Regular", 30),
        fill=MUTED,
    )
    xo, xc = x0 + (x1 - x0) * po / 0.6, x0 + (x1 - x0) * pc / 0.6
    dr.line([xc, y, xo, y], fill=GRID, width=10)
    dr.ellipse([xc - 20, y - 20, xc + 20, y + 20], fill=GRAY)
    dr.ellipse([xo - 24, y - 24, xo + 24, y + 24], fill=ORANGE)
    dr.text(
        (xo + 34 if xo >= xc else xo - 34, y),
        f"{100 * po:.0f}%",
        font=F("SemiBold", 44),
        fill=ORANGE,
        anchor="lm" if xo >= xc else "rm",
    )
ly = H - 110
dr.ellipse([70, ly - 20, 110, ly + 20], fill=ORANGE)
dr.text(
    (125, ly),
    "bee orchids (26 species)",
    font=F("SemiBold", 38),
    fill=ORANGE,
    anchor="lm",
)
dr.ellipse([650, ly - 17, 684, ly + 17], fill=GRAY)
dr.text(
    (700, ly),
    "other orchids (10 genera)",
    font=F("SemiBold", 38),
    fill=INK,
    anchor="lm",
)
dr.text(
    (70, H - 50),
    "“Not clearly above”: 95% CI of the ratio does not stay above 2x, the bar set before the test.",
    font=F("Regular", 28),
    fill=MUTED,
)
im.save("figures/models.png")
print(rows)
