"""Numbered contact sheets for blind visual labeling of PREREG B candidates (no scores on them).
One sheet per (species, kind) chunk of 30 tiles; tile numbers map to photo ids in labels_b_sheets/index.json.
Usage: python3 -I 12_label_sheets.py data/manifest_b.json images_b labels_b_sheets"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

man = json.load(open(sys.argv[1]))
img_dir, out = sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
T, COLS = 300, 6
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
index = {}
groups = {}
for x in man:
    groups.setdefault((x["species"], x["kind"]), []).append(x)
for (sp, kind), rows in groups.items():
    for c in range(0, len(rows), 30):
        chunk = rows[c : c + 30]
        name = f"{sp.split()[0][:4]}_{sp.split()[1][:4]}_{kind}_{c // 30 + 1}"
        rws = (len(chunk) + COLS - 1) // COLS
        S = Image.new("RGB", (COLS * T, rws * T + 50), "white")
        d = ImageDraw.Draw(S)
        d.text((10, 10), f"{sp} - candidates for: {kind}", fill="black", font=font)
        for k, x in enumerate(chunk):
            p = os.path.join(img_dir, f"{x['photo_id']}.jpg")
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert("RGB")
            im.thumbnail((T - 6, T - 6))
            ox, oy = (k % COLS) * T + 3, (k // COLS) * T + 53
            S.paste(im, (ox, oy))
            d.rectangle([ox, oy, ox + 46, oy + 34], fill="yellow")
            d.text((ox + 4, oy + 2), str(k + 1), fill="black", font=font)
            index[f"{name}:{k + 1}"] = x["photo_id"]
        S.save(os.path.join(out, name + ".jpg"), quality=85)
json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=0)
print(len(index), "tiles,", len(os.listdir(out)) - 1, "sheets")
