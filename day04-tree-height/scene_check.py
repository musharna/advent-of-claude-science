# REFERENCE: memory grill_tall_height_photos_2026-11-02.md "REVIVAL R3b" (frozen before this ran)
"""Scene filter: SAM 3 "sky" and "ground" area fractions per photo (threshold 0.5). usage: scene_check.py IMG_DIR OUT_CSV"""
import sys, csv, time
from pathlib import Path
import numpy as np
from PIL import Image
from _sam3 import find, load
src, out = Path(sys.argv[1]), Path(sys.argv[2])
sam, proc = load()
with open(out, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["photo", "sky_frac", "ground_frac"])
    files = sorted(src.glob("*.jpg")); t0 = time.time()
    for i, p in enumerate(files):
        im = Image.open(p).convert("RGB"); fr = []
        for t in ("sky", "ground"):
            m, _, _ = find(sam, proc, im, t, 0.5)
            fr.append(float(m.any(0).mean()) if len(m) else 0.0)
        w.writerow([p.stem, round(fr[0], 4), round(fr[1], 4)])
        if i % 200 == 0: print(f"{i}/{len(files)} {time.time() - t0:.0f}s", flush=True); fh.flush()
print(f"SCENE_DONE {len(files)}", flush=True)
