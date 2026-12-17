"""Photo grid for the post: typical form vs a named color form in four species (openly licensed Flickr photos).
Input: photos.csv (files under /mnt/c/advent-bulk/purpurata); fonts from day11 media. Output: fig_photos.png
(1080 x 1080). Usage: python3 make_photos.py"""

import csv
import re

from PIL import Image, ImageDraw, ImageFont

BULK = "/mnt/c/advent-bulk/purpurata"
FONTS = "/home/mjarnold/advent-of-claude-science/day11-purpurata-forms/media/fonts"
CJK = "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"
W, H, BG, INK, MUTED = 1080, 1080, (251, 250, 247), (27, 27, 27), (110, 110, 110)
GA = {"Rhynchostylis": "Rhy.", "Phalaenopsis": "Phal.", "Paphiopedilum": "Paph."}
# crop center (fraction of width, height) where the flower is off center
FOCUS = {"32856312790": (0.66, 0.5), "16707902666": (0.47, 0.45)}


def font(size, wght=400):
    f = ImageFont.truetype(f"{FONTS}/Inter-VF.ttf", size)
    f.set_variation_by_axes([min(max(size, 14), 32), wght])
    return f


def cover(im, w, h, fx=0.5, fy=0.5):
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = min(max(round(im.width * fx - w / 2), 0), im.width - w)
    y = min(max(round(im.height * fy - h / 2), 0), im.height - h)
    return im.crop((x, y, x + w, y + h))


def mixed_text(d, xy, text, size):
    """Inter for Latin text, a CJK font for Chinese characters in photographer names."""
    x, y = xy
    for part in re.split(r"([㐀-鿿]+)", text):
        f = ImageFont.truetype(CJK, size) if re.match(r"[㐀-鿿]", part) else font(size)
        d.text((x, y), part, font=f, fill=MUTED)
        x += d.textlength(part, font=f)


rows = list(csv.DictReader(open("photos.csv")))
species = list(dict.fromkeys(r["species"] for r in rows))
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
d.text(
    (48, 36), "Growers name color forms in many orchids", font=font(40, 700), fill=INK
)
d.text(
    (48, 92),
    "Typical flower above, a named color form below",
    font=font(25),
    fill=MUTED,
)
gx, top, gap, ch = 48, 196, 12, 380
cw = (W - 2 * gx - 3 * gap) // 4
for j, s in enumerate(species):
    x = gx + j * (cw + gap)
    g, e = s.split()
    d.text((x, top - 42), f"{GA[g]} {e}", font=font(23, 600), fill=INK)
    pair = sorted(
        [r for r in rows if r["species"] == s], key=lambda r: r["label"] != "typical"
    )
    for i, r in enumerate(pair):
        y = top + i * (ch + gap)
        im = Image.open(f"{BULK}/{r['file']}").convert("RGB")
        img.paste(cover(im, cw, ch, *FOCUS.get(r["flickr_id"], (0.5, 0.5))), (x, y))
        tw = d.textlength(r["label"], font=font(24, 600))
        d.rounded_rectangle(
            (x + 10, y + ch - 50, x + 26 + tw, y + ch - 12), 8, fill=(255, 255, 255)
        )
        d.text((x + 18, y + ch - 46), r["label"], font=font(24, 600), fill=INK)
names = ", ".join(dict.fromkeys(r["ownername"] for r in rows))
mixed_text(d, (48, H - 68), f"Photos (cropped): Flickr, {names}", 17)
mixed_text(
    d,
    (48, H - 42),
    "CC BY 2.0 and CC BY-SA 2.0; this image CC BY-SA 2.0; credits in the repo",
    17,
)
img.save("fig_photos.png")
