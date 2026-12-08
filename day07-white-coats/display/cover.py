"""Photo-led cover: per species a normal and a white-form photo side by side, with the white direction's AUC.
Pairs from data/chosen.json: median slot, else nearest filled one (whites prefer the lower); a photo that fits wins.
Run from coat-direction with the video venv -> cover.png (1080x1350)"""

import json

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PILOT = "/home/mjarnold/advent-work/albino-pilot/"
FONTS = "/home/mjarnold/advent-work/day08-id/fonts/"
BG, INK, DIM = (9, 11, 19), (238, 240, 246), (178, 186, 204)
GOLD, GOLD_PT, GRAY_PT = (255, 206, 138), (255, 176, 72), (120, 136, 178)
K = 2  # supersample
W, H = 1080 * K, 1350 * K
S = json.load(open("data/scores.json"))
CH = json.load(open("data/chosen.json"))
BOX = json.load(open("data/bbox.json"))
CRED = json.load(open("data/credits.json"))
SP = [
    ("Sciurus", "Sciurus carolinensis", "Gray squirrel"),
    ("Turdus", "Turdus migratorius", "American robin"),
    ("Buteo", "Buteo jamaicensis", "Red-tailed hawk"),
    ("Passer", "Passer domesticus", "House sparrow"),
    ("Corvus", "Corvus brachyrhynchos", "American crow"),
]
ORDER = {"normal": ["0.5", "0.15", "0.85"], "white": ["0.5", "0.2", "0.8"]}


def auc(pos, neg):
    pos, neg = np.asarray(pos)[:, None], np.asarray(neg)[None]
    return float(((pos > neg) + 0.5 * (pos == neg)).mean())


def fits(k, aspect=1.5):
    """True if the animal's box plus margin fits inside the photo at the cell's aspect (no fill needed)."""
    sz = Image.open(PILOT + CH[k]["img"]).size
    x0, y0, x1, y1 = BOX[k]
    cw = max((x1 - x0) * 1.3, (y1 - y0) * 1.3 * aspect)
    return cw <= sz[0] and cw / aspect <= sz[1]


def pick(sh, kind):
    """First filled slot in ORDER whose photo fits the cell; else the first filled slot."""
    ks = [f"{sh}/{kind}@{q}" for q in ORDER[kind] if f"{sh}/{kind}@{q}" in CH]
    return next((k for k in ks if fits(k)), ks[0])


def crop(k, w, h):
    """Whole animal (box + margin) at the cell's aspect; where the photo runs out, a blurred copy fills in."""
    im = Image.open(PILOT + CH[k]["img"]).convert("RGB")
    x0, y0, x1, y1 = BOX[k]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cw = max((x1 - x0) * 1.3, (y1 - y0) * 1.3 * w / h)
    ch = cw * h / w
    if cw <= im.size[0] and ch <= im.size[1]:
        cx = min(max(cx, cw / 2), im.size[0] - cw / 2)
        cy = min(max(cy, ch / 2), im.size[1] - ch / 2)
    sc = w / cw
    bg = im.resize((w, int(w * im.size[1] / im.size[0])) if im.size[0] / im.size[1] < w / h
                   else (int(h * im.size[0] / im.size[1]), h), Image.LANCZOS)
    bg = bg.crop(((bg.size[0] - w) // 2, (bg.size[1] - h) // 2, (bg.size[0] - w) // 2 + w, (bg.size[1] - h) // 2 + h))
    out = Image.blend(bg.filter(ImageFilter.GaussianBlur(18 * K)), Image.new("RGB", (w, h), BG), 0.35)
    fg = im.resize((max(1, round(im.size[0] * sc)), max(1, round(im.size[1] * sc))), Image.LANCZOS)
    fm = Image.new("L", fg.size, 0)  # feathered edge, seen only where the blurred fill shows
    ImageDraw.Draw(fm).rectangle((5 * K, 5 * K, fg.size[0] - 5 * K, fg.size[1] - 5 * K), fill=255)
    out.paste(fg, (round(w / 2 - cx * sc), round(h / 2 - cy * sc)), fm.filter(ImageFilter.GaussianBlur(3 * K)))
    return out


def font(name, px):
    return ImageFont.truetype(FONTS + name, px * K)


cv = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(cv)
cx = W / 2
hdr = "ADVENT OF CLAUDE SCIENCE"
d.text(
    (cx, 64 * K),
    " ".join(hdr),
    font=font("Inter-SemiBold.ttf", 18),
    fill=GOLD,
    anchor="mm",
)
d.text(
    (cx, 128 * K),
    "Learned from white squirrels, it ranks white birds too",
    font=font("Fraunces-Italic-Title.ttf", 41),
    fill=INK,
    anchor="mm",
)
d.text(
    (cx, 180 * K),
    "one direction in a biology image model, tested on photos not used to build it",
    font=font("Inter-Regular.ttf", 24),
    fill=DIM,
    anchor="mm",
)

PW, PH, GAP, LX, TOP, ROW = 288, 192, 14, 77, 262, 206
for j, (lab, col) in enumerate([("normal", GRAY_PT), ("white form", GOLD_PT)]):
    x = (LX + j * (PW + GAP) + PW / 2) * K
    d.ellipse((x - 70 * K, 236 * K - 5 * K, x - 60 * K, 236 * K + 5 * K), fill=col)
    d.text(
        (x - 52 * K, 236 * K),
        lab,
        font=font("Inter-Regular.ttf", 21),
        fill=DIM,
        anchor="lm",
    )
d.text(
    ((LX + 2 * PW + GAP + 36) * K, 236 * K),
    "ranks white higher · chance 50%",
    font=font("Inter-Regular.ttf", 19),
    fill=DIM,
    anchor="lm",
)

used = []
for i, (sh, sp, name) in enumerate(SP):
    y = (TOP + i * ROW) * K
    pct = round(
        100
        * auc(
            [r["wc"] for r in S if r["species"] == sp and r["set"] == "white"],
            [r["wc"] for r in S if r["species"] == sp and r["set"] == "normal"],
        )
    )
    for j, kind in enumerate(["normal", "white"]):
        k = pick(sh, kind)
        used.append(k)
        x = (LX + j * (PW + GAP)) * K
        ph = crop(k, PW * K, PH * K)
        m = Image.new("L", ph.size, 0)
        ImageDraw.Draw(m).rounded_rectangle(
            (0, 0, ph.size[0] - 1, ph.size[1] - 1), 14 * K, fill=255
        )
        cv.paste(ph, (int(x), int(y)), m)
        d.rounded_rectangle(
            (x, y, x + PW * K - 1, y + PH * K - 1),
            14 * K,
            outline=GOLD_PT if kind == "white" else GRAY_PT,
            width=3 * K,
        )
    tx = (LX + 2 * PW + GAP + 36) * K
    d.text(
        (tx, y + 58 * K),
        name,
        font=font("Inter-SemiBold.ttf", 25),
        fill=INK,
        anchor="lm",
    )
    d.text(
        (tx, y + 126 * K),
        f"{pct}%",
        font=font("Inter-Display-Bold.ttf", 64),
        fill=GOLD,
        anchor="lm",
    )

names = sorted({CRED[k]["name"] for k in used}, key=str.lower)
half = (len(names) + 1) // 2
for n, ln in enumerate(["Photos: iNaturalist, CC BY / CC0 \u2014 " + " · ".join(names[:half]) + " ·",
                        " · ".join(names[half:])]):
    d.text((cx, (1306 + n * 22) * K), ln, font=font("Inter-Regular.ttf", 15), fill=DIM, anchor="mm")
cv.resize((1080, 1350), Image.LANCZOS).save("cover.png")
print("pairs:", used)
print("credit line names:", len(names))
