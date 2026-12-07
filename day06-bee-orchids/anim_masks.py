# Masks for the animation: 24 random held-out bee orchid photos and 12 random held-out other-orchid photos (fixed seed,
# hits and misses alike), each resized to 512 px on the long side with SAM 3's "insect" mask (union, score >= 0.5).
# Output: anim/grid_<i>.npz (img, mask, group, hit, file). Usage (CUDA GPU): python anim_masks.py
import csv
import os
import random

import numpy as np
from PIL import Image

from _sam3 import find, load

sam, proc = load()
os.makedirs("anim", exist_ok=True)
R = list(csv.DictReader(open("heldout_sam.csv")))
rng = random.Random(11)
pick = rng.sample([r for r in R if r["group"] == "ophrys"], 24) + rng.sample(
    [r for r in R if r["group"] != "ophrys"], 12
)
for i, r in enumerate(pick):
    im = Image.open(r["file"]).convert("RGB")
    im.thumbnail((512, 512))
    m, s, _ = find(sam, proc, im, "insect", 0.5)
    mask = m.any(0) if len(m) else np.zeros((im.height, im.width), bool)
    np.savez_compressed(
        f"anim/grid_{i:02d}.npz",
        img=np.asarray(im),
        mask=mask,
        group=r["group"],
        hit=int(len(m) > 0),
        src=r["file"],
    )
print(
    "hits ophrys",
    sum(np.load(f"anim/grid_{i:02d}.npz")["hit"] for i in range(24)),
    "of 24; other",
    sum(np.load(f"anim/grid_{i:02d}.npz")["hit"] for i in range(24, 36)),
    "of 12",
    flush=True,
)
