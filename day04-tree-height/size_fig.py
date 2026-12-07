# Typical tree per LiDAR height class (median LiDAR height) beside the height its photo gave (median photo/LiDAR
# ratio in the class), as tree shapes on one meter scale. Input: results/per_tree.csv (scored trees).
# Output: figures/size_classes.png (1800x1350, sized for a phone feed). Usage: python size_fig.py
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

t = pd.read_csv("results/per_tree.csv")
t = t[t["pool"]].copy()
edges, labs = [0, 5, 10, 20, 60], ["under 5 m", "5 to 10 m", "10 to 20 m", "over 20 m"]
t["bin"] = pd.cut(t.lidar_h, edges, labels=labs)
g = (
    t.assign(r=t.h_photo / t.lidar_h)
    .groupby("bin", observed=True)
    .agg(n=("r", "size"), ratio=("r", "median"), lidar=("lidar_h", "median"))
)

S, W, H = 2, 1800, 1350
INK, ORANGE, MUTED, GRID, BG = (
    (40, 40, 40),
    (201, 102, 43),
    (130, 130, 130),
    (225, 223, 216),
    (251, 250, 247),
)
F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s * S)
im = Image.new("RGB", (W * S, H * S), BG)
dr = ImageDraw.Draw(im)
base, ppm = 1010, 29  # ground line (px), px per meter
x0, colw = 130, 415


def tree(cx, h, fill, outline, w):
    """Trunk and crown; crown width w is the same within a pair, only the height differs. Output px."""
    crown_w, trunk_w = w * 0.26, max(8, w * 0.045)
    box = lambda a, b, c, d: [a * S, b * S, c * S, d * S]
    dr.rectangle(
        box(cx - trunk_w / 2, base - h * 0.42, cx + trunk_w / 2, base),
        fill=fill,
        outline=outline,
        width=4 * S,
    )
    dr.ellipse(
        box(cx - crown_w / 2, base - h, cx + crown_w / 2, base - h * 0.32),
        fill=fill,
        outline=outline,
        width=4 * S,
    )


for m in range(0, 21, 10):
    y = (base - m * ppm) * S
    dr.line([(x0 - 20) * S, y, (W - 40) * S, y], fill=GRID, width=S)
    dr.text(
        ((x0 - 30) * S, y), f"{m} m", font=F("Regular", 36), fill=MUTED, anchor="rm"
    )
for i, (lab, r) in enumerate(g.iterrows()):
    cx = x0 + colw * i + colw / 2
    hl, hp = r.lidar * ppm, r.lidar * r.ratio * ppm
    off = max(55, 0.13 * hl + 25)  # half the crown width (0.26 x hl) + a gap
    tree(cx - off, hl, (226, 224, 218), INK, hl)
    tree(cx + off, hp, ORANGE, ORANGE, hl)
    pct = f"{(r.ratio - 1) * 100:+.0f}%".replace("-", "−")
    dr.text(
        (cx * S, (base + 30) * S), lab, font=F("SemiBold", 48), fill=INK, anchor="mt"
    )
    dr.text(
        (cx * S, (base + 95) * S),
        f"photo {pct}",
        font=F("SemiBold", 60),
        fill=ORANGE,
        anchor="mt",
    )
    dr.text(
        (cx * S, (base + 175) * S),
        f"{int(r.n)} trees",
        font=F("Regular", 38),
        fill=MUTED,
        anchor="mt",
    )
dr.text(
    (60 * S, 45 * S),
    "Small trees read tall, tall trees read short",
    font=F("SemiBold", 66),
    fill=INK,
)
y = 150
dr.ellipse([60 * S, (y - 14) * S, 88 * S, (y + 14) * S], fill=(226, 224, 218), outline=INK, width=4 * S)
dr.text((102 * S, y * S), "LiDAR", font=F("SemiBold", 44), fill=INK, anchor="lm")
dr.ellipse([290 * S, (y - 14) * S, 318 * S, (y + 14) * S], fill=ORANGE)
dr.text((332 * S, y * S), "one photo", font=F("SemiBold", 44), fill=ORANGE, anchor="lm")
dr.text(
    (60 * S, (y + 50) * S),
    "median tree per height class, 478 trees, 3 cities; LiDAR misses some small treetops",
    font=F("Regular", 34),
    fill=MUTED,
)
im.resize((W, H), Image.LANCZOS).save("figures/size_classes.png")
print(g.round(2))
