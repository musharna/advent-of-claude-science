# Blind check: per mimic with a passing model, up to 30 mimic and 30 relative photos called by a
# passing model, shuffled together into numbered contact sheets with no labels; the key is kept separately.
# Output: blind/<mimic>_<k>.jpg and blind/key.csv. Usage: python blindcheck.py
import os

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

R = pd.read_csv("results/rates.csv")
C = pd.read_csv("results/calls.csv")
os.makedirs("blind", exist_ok=True)
rng = np.random.default_rng(7)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
key = []
for m, g in R[R.verdict == "PASS"].groupby("mimic", sort=False):
    d = C[C.mimic == m]
    hit = d[g.model.tolist()].any(axis=1)
    pick = []
    for role in ("mimic", "relative"):
        f = d[hit & (d.role == role)].file.values
        pick += [(x, role) for x in rng.permutation(f)[:30]]
    pick = [pick[i] for i in rng.permutation(len(pick))]
    for s in range(0, len(pick), 20):
        sheet = Image.new("RGB", (5 * 320, 4 * 320), "white")
        for j, (f, role) in enumerate(pick[s : s + 20]):
            n = s + j + 1
            im = Image.open(f).convert("RGB")
            im.thumbnail((316, 316))
            x, y = (j % 5) * 320, (j // 5) * 320
            sheet.paste(im, (x + 2, y + 2))
            ImageDraw.Draw(sheet).text((x + 8, y + 6), str(n), fill="yellow", font=font, stroke_width=3,
                                       stroke_fill="black")
            key.append(dict(mimic=m, n=n, file=f, role=role, models=",".join(g.model)))
        sheet.save(f"blind/{m}_{s // 20 + 1}.jpg", quality=85)
pd.DataFrame(key).to_csv("blind/key.csv", index=False)
print(pd.DataFrame(key).groupby(["mimic", "role"]).size())
