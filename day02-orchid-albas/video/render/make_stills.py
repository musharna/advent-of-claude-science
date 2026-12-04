"""Three stills for the day 2 reply (PCA split, Disa ranking, alba wall), cut from renderer previews, each with a
photo-credit strip naming the photographers of the photos visible in it (data/still_credits.json)."""
import json, textwrap
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-Regular.ttf", 24)
CR = json.load(open("data/still_credits.json"))
for i, (png, key) in enumerate([("pf_036.5.png", "pca"), ("pf_064.6.png", "disa"), ("pf_069.8.png", "wall")], 1):
    im = Image.open(png).convert("RGB")
    names = list(dict.fromkeys(a.replace("(c) ", "").split(", some rights")[0] for a in CR[key] if "no rights reserved" not in a))
    n0 = sum("no rights reserved" in a for a in CR[key])
    s = "Photos (cropped), iNaturalist: " + ", ".join(names) + " (CC BY)" + (f"; {n0} CC0" if n0 else "") + ". Video + full credits in the post above."
    lines = textwrap.wrap(s, 82)
    out = Image.new("RGB", (im.width, im.height + 24 + 32 * len(lines)), (20, 22, 27))
    out.paste(im, (0, 0)); d = ImageDraw.Draw(out)
    for k, ln in enumerate(lines): d.text((60, im.height + 8 + 32 * k), ln, font=F, fill=(150, 156, 168))
    out.save(f"stills/day2_reply_{i}_{key}.png"); print(out.size, lines)
