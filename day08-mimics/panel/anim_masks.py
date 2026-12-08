# Masks for the animation: SAM 3's target-word mask (union, score >= 0.5) on the four hero photos (examples.csv), and
# on 12 random ant-mimic spider and 12 random other jumping spider photos (fixed seed, hits and misses alike), each
# resized to 768 px on the long side. Output: anim/hero_<mimic>.npz, anim/grid_<i>.npz. Usage (CUDA GPU): python anim_masks.py
import csv
import os
import random

import numpy as np
from _sam3 import find, load
from panel import PANEL
from PIL import Image


def run(file, word, out, **meta):
    im = Image.open(file).convert("RGB")
    im.thumbnail((768, 768))
    m, s, _ = find(sam, proc, im, word, 0.5)
    mask = m.any(0) if len(m) else np.zeros((im.height, im.width), bool)
    np.savez_compressed(
        out,
        img=np.asarray(im),
        mask=mask,
        hit=int(len(m) > 0),
        score=float(s.max()) if len(s) else 0.0,
        src=file,
        **meta,
    )
    return int(len(m) > 0)


sam, proc = load()
os.makedirs("anim", exist_ok=True)
for r in csv.DictReader(open("examples.csv")):
    if r["role"] == "mimic" and r["mimic"] in (
        "ant_spider",
        "clearwing",
        "coral_mimic",
        "owl_butterfly",
    ):
        print(
            r["mimic"],
            run(r["file"], PANEL[r["mimic"]]["word"], f"anim/hero_{r['mimic']}.npz"),
            flush=True,
        )
P = [r for r in csv.DictReader(open("photos.csv")) if r["mimic"] == "ant_spider"]
rng = random.Random(8)
pick = rng.sample([r for r in P if r["role"] == "mimic"], 12) + rng.sample(
    [r for r in P if r["role"] == "relative"], 12
)
hits = [
    run(r["file"], "ant", f"anim/grid_{i:02d}.npz", role=r["role"])
    for i, r in enumerate(pick)
]
print(
    "ant hits: mimics",
    sum(hits[:12]),
    "of 12; relatives",
    sum(hits[12:]),
    "of 12",
    flush=True,
)
