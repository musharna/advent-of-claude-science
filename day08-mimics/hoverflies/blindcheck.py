# Blind check: 40 random wasp-mimic photos SAM 3 calls "wasp", plus 40 random wasp-mimic
# photos CLIP ViT-L/14 calls "wasp", shuffled into numbered contact sheets with no species shown.
# Output: blind/sheet_<k>.jpg and blind/key.csv. Usage: python blindcheck.py
import os

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

P = pd.read_csv("photos.csv")
P = P[P.group == "wasp_mimic"]
P = P[P.groupby("taxon").file.transform("size") >= 15].reset_index(drop=True)
S = pd.read_csv("sam.csv").set_index("file").reindex(P.file)
E = np.load("emb_clip_l14.npz")
A = pd.read_csv("photos.csv").file
clip = pd.Series((E["img"] @ E["txt"].T).argmax(1) == 1, index=A).reindex(P.file).values
rng = np.random.default_rng(7)
pick = {}
for model, hit in (("sam3", S.n_wasp.values > 0), ("clip_l14", clip)):
    for f in rng.permutation(P.file.values[hit])[:40]:
        pick.setdefault(f, []).append(model)
files = [list(pick)[i] for i in rng.permutation(len(pick))]
os.makedirs("blind", exist_ok=True)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
key = []
for s in range(0, len(files), 20):
    sheet = Image.new("RGB", (5 * 320, 4 * 320), "white")
    for j, f in enumerate(files[s : s + 20]):
        n = s + j + 1
        im = Image.open(f).convert("RGB")
        im.thumbnail((316, 316))
        x, y = (j % 5) * 320, (j // 5) * 320
        sheet.paste(im, (x + 2, y + 2))
        ImageDraw.Draw(sheet).text(
            (x + 8, y + 6),
            str(n),
            fill="yellow",
            font=font,
            stroke_width=3,
            stroke_fill="black",
        )
        key.append(
            dict(
                n=n,
                file=f,
                taxon=P.taxon[P.file == f].iloc[0],
                models=",".join(pick[f]),
            )
        )
    sheet.save(f"blind/sheet_{s // 20 + 1}.jpg", quality=85)
pd.DataFrame(key).to_csv("blind/key.csv", index=False)
print(len(key), "photos;", pd.DataFrame(key).models.value_counts().to_dict())
