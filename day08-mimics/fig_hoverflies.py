# Post figure 2: per wasp-mimic hoverfly species, human-rated wasp likeness (Penney et al. 2012) against the share
# of its photos CLIP calls a wasp, with real wasps and non-mimic flies for reference.
# Input: hoverflies/results/species_rates.csv, hoverflies/penney_fidelity.csv, hoverflies/photos/.
# Output: figures/hoverflies.png. Usage: python fig_hoverflies.py
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s)
INK, MUTED, BG, ORANGE, GRAY, GRID = (
    (34, 34, 34),
    (120, 120, 114),
    (250, 249, 246),
    (232, 106, 18),
    (150, 148, 140),
    (225, 223, 216),
)
S = pd.read_csv("hoverflies/results/species_rates.csv")
fid = (
    pd.read_csv("hoverflies/penney_fidelity.csv")
    .set_index("species")
    .fidelity_hr_scaled
)
M = S[S.group == "wasp_mimic"].assign(fid=lambda d: d.taxon.map(fid))
ref = {g: S[S.group == g].clip_l14.mean() for g in ("wasp", "fly")}
P = pd.read_csv("hoverflies/photos.csv")
# label offset from the point and text anchor, placed by hand to avoid other points and lines
LABEL = {
    "Spilomyia longicornis": ((-30, -8), "rm"),
    "Temnostoma alternans": ((10, 28), "lt"),
    "Spilomyia sayi": ((-30, 0), "rm"),
    "Sphaerophoria scripta": ((30, 0), "lm"),
    "Syritta pipiens": ((0, 30), "mt"),
}
pct = lambda v: f"{int(100 * v + 0.5)}%"  # half up: 0.925 -> 93%

W, H = 1800, 1260
x0, x1, y0, y1 = 200, 1700, 1080, 330  # plot box: y0 is 0%, y1 is 100%
X = lambda v: x0 + 40 + (x1 - x0 - 80) * v  # padded so end dots stay inside
Y = lambda v: y0 - (y0 - y1) * v
im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (70, 45), "Hoverflies: the better the disguise,", font=F("SemiBold", 62), fill=INK
)
dr.text((70, 120), "the more often CLIP says “wasp”", font=F("SemiBold", 62), fill=INK)
dr.text(
    (70, 210),
    "21 wasp-mimicking hoverfly species. Rank correlation 0.63 (95% CI 0.21 to 0.89).",
    font=F("Regular", 36),
    fill=MUTED,
)
for p in (0, 25, 50, 75, 100):
    if p:
        dr.line([x0, Y(p / 100), x1, Y(p / 100)], fill=GRID, width=2)
    dr.text(
        (x0 - 20, Y(p / 100)), f"{p}%", font=F("Regular", 30), fill=MUTED, anchor="rm"
    )
for g, name in (("wasp", "real wasps"), ("fly", "flies that don't mimic")):
    y = Y(ref[g])
    for x in range(x0, x1, 28):
        dr.line([x, y, x + 14, y], fill=GRAY, width=4)
    dr.text(
        (x1, y - 12) if g == "fly" else (x0 + 10, y - 12),
        f"{name} {pct(ref[g])}",
        font=F("SemiBold", 30),
        fill=GRAY,
        anchor="rb" if g == "fly" else "lb",
    )
for _, r in M.iterrows():
    x, y = X(r.fid), Y(r.clip_l14)
    dr.ellipse([x - 18, y - 18, x + 18, y + 18], fill=ORANGE)
    if r.taxon in LABEL:
        (dx, dy), a = LABEL[r.taxon]
        dr.text(
            (x + dx, y + dy),
            r.taxon,
            font=F("Regular", 30),
            fill=INK,
            anchor=a,
        )
dr.text(
    (x0, y0 + 30), "least wasp-like", font=F("Regular", 30), fill=MUTED, anchor="lt"
)
dr.text((x1, y0 + 30), "most wasp-like", font=F("Regular", 30), fill=MUTED, anchor="rt")
dr.text(
    ((x0 + x1) / 2, y0 + 30),
    "rated by people",
    font=F("SemiBold", 32),
    fill=INK,
    anchor="mt",
)
dr.text(
    (70, y1 - 60), "share of photos CLIP calls “wasp”", font=F("SemiBold", 32), fill=INK
)
dr.text(
    (70, H - 60),
    "x: human rating score, Penney et al., Nature 2012, least to most wasp-like of 31 species. Photos: iNaturalist.",
    font=F("Regular", 28),
    fill=MUTED,
)
im.save("figures/hoverflies.png")
print(M[["taxon", "fid", "clip_l14"]].sort_values("fid").to_string(index=False), ref)
