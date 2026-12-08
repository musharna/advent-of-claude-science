"""SAM 3 "animal" focal instance (same rule as the pilot's 04_mask_white.py) -> bounding box in original pixels.
assetgen env, GPU. Run from albino-pilot dir: python -s bbox.py chosen.json out.json"""

import json
import sys

import numpy as np
import os

import torch
from PIL import Image
from transformers import Sam3Model, Sam3Processor

C = json.load(open(sys.argv[1]))
W = str(__import__("pathlib").Path.home() / ".cache/asset-gen/weights/sam3")
DEV = os.environ.get("BBOX_DEVICE", "cuda")
DT = torch.bfloat16 if DEV == "cuda" else torch.float32
model = Sam3Model.from_pretrained(W, dtype=DT).to(DEV).eval()
proc = Sam3Processor.from_pretrained(W)
P = __import__("pathlib").Path(sys.argv[2])
out = json.load(open(P)) if P.exists() else {}  # resume
for n, (k, x) in enumerate(C.items()):
    if k in out:
        continue
    if n % 10 == 0:
        json.dump(out, open(P, "w"), indent=0)
        print(n, flush=True)
    im0 = Image.open(x["img"]).convert("RGB")
    im = im0.copy()
    if max(im.size) > 1024:
        im.thumbnail((1024, 1024))
    sc = im0.size[0] / im.size[0]
    inp = proc(images=im, text="animal", return_tensors="pt").to(DEV)
    inp["pixel_values"] = inp["pixel_values"].to(DT)
    with torch.no_grad():
        o = model(**inp)
    r = proc.post_process_instance_segmentation(
        o, threshold=0.5, mask_threshold=0.5, target_sizes=[im.size[::-1]]
    )[0]
    m = r["masks"].bool().cpu().numpy()
    H, Wd = m.shape[1:]
    hd = np.hypot(H, Wd) / 2
    best, bi = -1, -1
    for j, mm in enumerate(m):
        ys, xs = np.nonzero(mm)
        if not len(ys):
            continue
        s = (
            len(ys)
            / (H * Wd)
            * (1 - np.hypot(ys.mean() - H / 2, xs.mean() - Wd / 2) / hd)
        )
        if s > best:
            best, bi = s, j
    if bi < 0:
        out[k] = None  # no animal found
        continue
    ys, xs = np.nonzero(m[bi])
    out[k] = [
        float(xs.min() * sc),
        float(ys.min() * sc),
        float((xs.max() + 1) * sc),
        float((ys.max() + 1) * sc),
    ]
json.dump(out, open(sys.argv[2], "w"), indent=0)
print(len(out), "boxes")
