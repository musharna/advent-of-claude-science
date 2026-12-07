# Best-scoring held-out SAM 3 "insect" hit per chosen Ophrys species; saves image + union mask for the figure.
# Output: fig_masks/<species>.npz (img, mask, src) and fig_candidates.jpg. Usage (CUDA GPU): python fig_candidates.py
import csv, os
import numpy as np
from PIL import Image, ImageDraw
from _sam3 import find, load
SP = ["Ophrys cretica", "Ophrys umbilicata", "Ophrys scolopax", "Ophrys apifera", "Ophrys oestrifera",
      "Ophrys bombyliflora", "Ophrys speculum", "Ophrys insectifera"]
sam, proc = load(); os.makedirs("fig_masks", exist_ok=True)
rows = [r for r in csv.DictReader(open("heldout_sam.csv")) if r["taxon"] in SP and int(r["n_insect"]) > 0]
sheet = Image.new("RGB", (4 * 450, 2 * 480), "white"); dr = ImageDraw.Draw(sheet)
for k, sp in enumerate(SP):
    best = sorted([r for r in rows if r["taxon"] == sp], key=lambda r: -float(r["s_insect"]))[:3]
    for j, r in enumerate(best):
        im = Image.open(r["file"]).convert("RGB"); m, s, _ = find(sam, proc, im, "insect", 0.5)
        np.savez_compressed(f"fig_masks/{sp.split()[1]}_{j}.npz", img=np.asarray(im), mask=m.any(0), src=r["file"])
    im = Image.open(best[0]["file"]).convert("RGB"); m = np.load(f"fig_masks/{sp.split()[1]}_0.npz")["mask"]
    a = np.asarray(im).astype(float); a[m] = 0.45 * a[m] + 0.55 * np.array([220, 110, 30])
    t = Image.fromarray(a.astype(np.uint8)); t.thumbnail((440, 440)); x, y = (k % 4) * 450, (k // 4) * 480
    sheet.paste(t, (x + 5, y + 5)); dr.text((x + 5, y + 455), f"{k} {sp} {best[0]['s_insect']} {im.size}", fill="black")
sheet.save("fig_candidates.jpg", quality=88)
