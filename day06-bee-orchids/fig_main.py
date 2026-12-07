# Post figure: four held-out bee orchid photos with SAM 3's "insect" outline, and the held-out hit rates.
# Input: fig_masks/<species>_0.npz (fig_candidates.py), heldout.csv, heldout_sam.csv. Output: figures/sam_insect.png.
# Usage: python fig_main.py
import csv
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation

FONT = "fonts/Inter-{}.ttf"
F = lambda w, s: ImageFont.truetype(FONT.format(w), s)
INK, MUTED, BG, ORANGE, GRAY = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (170, 168, 160),
)
SP = ["cretica", "umbilicata", "oestrifera", "insectifera"]
H = {r["file"]: r for r in csv.DictReader(open("heldout.csv"))}
S = list(csv.DictReader(open("heldout_sam.csv")))
rate = lambda grp: (
    sum(int(r["n_insect"]) > 0 for r in S if r["group"] in grp),
    sum(r["group"] in grp for r in S),
)
(ho, no), (hc, nc) = rate({"ophrys"}), rate({"orchid_control", "orchid_new"})
W, Hh, T = 1800, 1350, 400
im = Image.new("RGB", (W, Hh), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (70, 50),
    "An AI model finds an “insect” in half of bee orchid photos",
    font=F("SemiBold", 58),
    fill=INK,
)
dr.text(
    (70, 130),
    "Orange: what SAM 3 outlines when asked for “insect”. No insect is there.",
    font=F("Regular", 38),
    fill=MUTED,
)
credits = []
for k, sp in enumerate(SP):
    z = np.load(f"fig_masks/{sp}_0.npz")
    a, m = z["img"], z["mask"]
    ys, xs = np.where(m)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    half = int(max(np.ptp(ys), np.ptp(xs)) * 0.75)
    half = int(min(half, cy, cx, a.shape[0] - cy, a.shape[1] - cx))
    y0, x0 = int(cy - half), int(cx - half)
    a, m = (
        a[y0 : y0 + 2 * half, x0 : x0 + 2 * half],
        m[y0 : y0 + 2 * half, x0 : x0 + 2 * half],
    )
    edge = binary_dilation(m, iterations=max(6, half // 30)) & ~m
    a = a.copy()
    a[m] = (0.82 * a[m] + 0.18 * np.array(ORANGE)).astype(np.uint8)
    a[edge] = ORANGE
    tile = Image.fromarray(a).resize((T, T), Image.LANCZOS)
    x = 70 + k * (T + 20)
    im.paste(tile, (x, 210))
    dr.text((x, 625), f"Ophrys {sp}", font=F("SemiBold", 34), fill=INK)
    r = H[str(z["src"])]
    credits.append(
        r["credit"].replace("(c) ", "").replace(", some rights reserved (CC BY)", "")
    )
y0, barx, barw = 760, 520, 1150
dr.text(
    (70, y0), "Held-out photos with an “insect” found", font=F("SemiBold", 44), fill=INK
)
for j, (lab, h, n, col) in enumerate(
    [("bee orchids", ho, no, ORANGE), ("other orchids", hc, nc, GRAY)]
):
    y = y0 + 90 + j * 150
    dr.text((70, y + 10), lab, font=F("SemiBold", 48), fill=INK)
    dr.rectangle([barx, y, barx + barw * h / n, y + 90], fill=col)
    dr.text(
        (barx + barw * h / n + 20, y + 8),
        f"{100 * h / n:.0f}%",
        font=F("SemiBold", 64),
        fill=col if j == 0 else INK,
    )
    dr.text(
        (barx + barw * h / n + 20, y + 80),
        f"{h} of {n} photos",
        font=F("Regular", 34),
        fill=MUTED,
    )
import re
ratio = re.search(r"ratio ([\d.]+) \[([\d.]+), ([\d.]+)\]", open("results/sam_heldout.txt").readline()).groups()
dr.text((70, y0 + 400), f"{float(ratio[0]):.1f} times as often (95% CI {float(ratio[1]):.1f} to {float(ratio[2]):.1f})",
        font=F("SemiBold", 40), fill=INK)
names = sorted(set(credits), key=credits.index)
dr.text((70, 1225), f"Photos: {', '.join(names)}, iNaturalist, CC BY. SAM 3 (Meta), prompt \u201cinsect\u201d, confidence 0.5 or more.",
        font=F("Regular", 32), fill=MUTED)
dr.text((70, 1272), "26 bee orchid species (14 to 100% in each species with 12+ photos), 10 other orchid genera.", font=F("Regular", 32), fill=MUTED)
os.makedirs("figures", exist_ok=True)
im.save("figures/sam_insect.png")
print(ho, no, hc, nc)
