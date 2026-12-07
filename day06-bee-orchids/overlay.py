# Draw SAM 3 "insect" masks (orange) on a fixed random sample of flagged orchid photos, to see what was called an insect.
# Output: overlay_sheet.jpg. Usage (CUDA GPU): python overlay.py
import csv, random
import numpy as np
from PIL import Image, ImageDraw
from _sam3 import find, load
sam, proc = load()
grp = {r["file"]: r for r in csv.DictReader(open("photos.csv"))}
fl = [grp[r["file"]] for r in csv.DictReader(open("crops.csv")) if r["insect_on_orchid"] == "1" and grp[r["file"]]["group"] == "ophrys"]
f = random.Random(2).sample(fl, 24)
W = 6; sheet = Image.new("RGB", (W * 300, 4 * 320), "white"); dr = ImageDraw.Draw(sheet)
for k, r in enumerate(f):
    im = Image.open(r["file"]).convert("RGB"); m, s, _ = find(sam, proc, im, "insect", 0.5)
    a = np.asarray(im).astype(float)
    if len(m):
        mm = m.any(0); a[mm] = 0.45 * a[mm] + 0.55 * np.array([220, 110, 30])
    t = Image.fromarray(a.astype(np.uint8)); t.thumbnail((290, 290)); x, y = (k % W) * 300, (k // W) * 320
    sheet.paste(t, (x + 5, y + 5)); dr.text((x + 5, y + 298), f"{k} {r["taxon"].split()[1]} n={len(m)} s={s.max() if len(s) else 0:.2f}", fill="black")
sheet.save("overlay_sheet.jpg", quality=88)
