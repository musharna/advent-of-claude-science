# Post figure 2: per wasp-mimic hoverfly species, human-rated wasp likeness (Penney et al. 2012) against the share
# of its photos CLIP calls a wasp, with real wasps and non-mimic flies for reference, and example photos.
# Input: hoverflies/results/species_rates.csv, hoverflies/penney_fidelity.csv, hoverflies/examples.csv, photos/.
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
EX = pd.read_csv("hoverflies/examples.csv")
pct = lambda v: f"{int(100 * v + 0.5)}%"  # half up: 0.925 -> 93%

W, H, D = 1900, 1320, 150  # D: photo diameter
x0, x1, y0, y1 = 200, 1640, 1130, 410  # plot box: y0 is 0%, y1 is 100%
X = lambda v: x0 + 40 + (x1 - x0 - 80) * v  # padded so end dots stay inside
Y = lambda v: y0 - (y0 - y1) * v
# photo center offset from the point, and where its name goes; placed by hand to avoid points and lines
PHOTO = {
    "Syritta pipiens": ((40, -215), "above"),
    "Sphaerophoria scripta": ((215, 10), "right"),
    "Spilomyia longicornis": ((-110, 200), "below"),
}
TEXT = {"Spilomyia sayi": ((-30, 0), "rm"), "Temnostoma alternans": ((0, 28), "mt")}


def disc(f, ring):
    im = Image.open("hoverflies/" + f).convert("RGB")
    w, h = im.size
    c = min(w, h)
    im = im.crop(((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c))
    im = im.resize((D * 4, D * 4))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, D * 4, D * 4], fill=255)
    out = Image.new("RGB", (D * 4 + 32, D * 4 + 32), ring)
    m2 = Image.new("L", out.size, 0)
    ImageDraw.Draw(m2).ellipse([0, 0, D * 4 + 32, D * 4 + 32], fill=255)
    out.paste(im, (16, 16), mask)
    return out.resize((D + 8, D + 8), Image.LANCZOS), m2.resize(
        (D + 8, D + 8), Image.LANCZOS
    )


def put(file, cx, cy, ring):
    p, m = disc(file, ring)
    im.paste(p, (int(cx - (D + 8) / 2), int(cy - (D + 8) / 2)), m)


im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text(
    (70, 45), "Hoverflies: the better the disguise,", font=F("SemiBold", 62), fill=INK
)
dr.text((70, 120), "the more often CLIP says “wasp”", font=F("SemiBold", 62), fill=INK)
dr.text(
    (70, 210),
    "Rank correlation 0.57 (95% CI 0.14 to 0.84), choosing among bee, wasp, fly and flower.",
    font=F("Regular", 36),
    fill=MUTED,
)
dr.text(
    (70, 256),
    "With every animal's name on the list it is 0.32 (-0.16 to 0.71), too weak to tell.",
    font=F("Regular", 36),
    fill=MUTED,
)
dr.text(
    (70, y1 - 75), "share of photos CLIP calls “wasp”", font=F("SemiBold", 32), fill=INK
)
for p in (0, 25, 50, 75, 100):
    if p:
        dr.line([x0, Y(p / 100), x1, Y(p / 100)], fill=GRID, width=2)
    dr.text(
        (x0 - 20, Y(p / 100)), f"{p}%", font=F("Regular", 30), fill=MUTED, anchor="rm"
    )
# reference lines end in a photo of the group, in the right margin
cx = x1 + 112
for g, name, up in (("wasp", "real wasps", False), ("fly", "non-mimic flies", True)):
    y = Y(ref[g])
    for x in range(x0, cx - D // 2, 28):
        dr.line([x, y, min(x + 14, cx - D // 2), y], fill=GRAY, width=4)
    put(EX.file[EX.group == g].iloc[0], cx, y, GRAY)
    ty = y - D / 2 - 12 if up else y + D / 2 + 12
    dr.text(
        (cx, ty),
        f"{name} {pct(ref[g])}",
        font=F("SemiBold", 28),
        fill=MUTED,
        anchor="mb" if up else "mt",
    )
pts = {r.taxon: (X(r.fid), Y(r.clip_l14)) for _, r in M.iterrows()}
for t, ((dx, dy), side) in PHOTO.items():
    x, y = pts[t]
    dr.line([x, y, x + dx, y + dy], fill=GRAY, width=3)
for x, y in pts.values():
    dr.ellipse([x - 18, y - 18, x + 18, y + 18], fill=ORANGE)
for t, ((dx, dy), side) in PHOTO.items():
    x, y = pts[t]
    px, py = x + dx, y + dy
    put(EX.file[EX.taxon == t].iloc[0], px, py, ORANGE)
    xy, a = {
        "above": ((px, py - D / 2 - 14), "mb"),
        "below": ((px, py + D / 2 + 14), "mt"),
        "right": ((px + D / 2 + 18, py), "lm"),
    }[side]
    b = dr.textbbox(xy, t, font=F("Regular", 30), anchor=a)
    dr.rectangle([b[0] - 8, b[1] - 4, b[2] + 8, b[3] + 4], fill=BG)
    dr.text(xy, t, font=F("Regular", 30), fill=INK, anchor=a)
for t, ((dx, dy), a) in TEXT.items():
    x, y = pts[t]
    dr.text((x + dx, y + dy), t, font=F("Regular", 30), fill=INK, anchor=a)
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
    (70, H - 60),
    "x: human wasp-likeness score, Penney et al., Nature 2012 (scaled over their 31 species). 21 species, 31 to 40 iNaturalist photos each.",
    font=F("Regular", 28),
    fill=MUTED,
)
im.save("figures/hoverflies.png")
print(M[["taxon", "fid", "clip_l14"]].sort_values("fid").to_string(index=False), ref)
