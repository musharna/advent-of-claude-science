# Contact sheets for the bird-droppings label passes (PREREG.md section 2): candidates shuffled with a pass seed, 4x4 numbered
# 300 px thumbnails per sheet. Usage: python sheets.py <cand.csv> <seed> <outdir>. Output: <outdir>/sheet_NN.jpg, index.csv.
import os, sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw, ImageFont
C, seed, out = pd.read_csv(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True)
C = C.iloc[np.random.default_rng(seed).permutation(len(C))].reset_index(drop=True)
C["num"] = np.arange(1, len(C) + 1); C["sheet"] = (C.num - 1) // 16
font = ImageFont.load_default(size=28)
for s, g in C.groupby("sheet"):
    S = Image.new("RGB", (4 * 310, 4 * 310), "white"); d = ImageDraw.Draw(S)
    for k, (_, r) in enumerate(g.iterrows()):
        im = Image.open(r.file).convert("RGB"); im.thumbnail((300, 300)); x, y = (k % 4) * 310 + 5, (k // 4) * 310 + 5
        S.paste(im, (x + (300 - im.width) // 2, y + (300 - im.height) // 2))
        d.rectangle([x, y, x + 52, y + 34], fill="yellow"); d.text((x + 4, y + 2), str(r.num), fill="black", font=font)
    S.save(f"{out}/sheet_{s:02d}.jpg", quality=88)
C[["num", "sheet", "obs", "file"]].to_csv(f"{out}/index.csv", index=False); print(len(C), "photos", C.sheet.max() + 1, "sheets")
