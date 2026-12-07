# SAM 3 crops for the crop check: drop orchid photos with a real insect; crop orchids to the largest
# "flower", insects to the largest "insect" (box + 15% per side). Output: crops/<same path>.jpg, crops.csv.
# Usage (CUDA GPU, gated facebook/sam3 weights): python crop.py
import csv, os, signal, sys
import numpy as np
from PIL import Image
from _sam3 import find, load
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(5400)
sam, proc = load()
rows = list(csv.DictReader(open("photos.csv"))); out = []
for k, r in enumerate(rows):
    im = Image.open(r["file"]).convert("RGB"); W, H = im.size
    res = dict(file=r["file"], insect_on_orchid=0, crop="")
    if r["group"] != "insect":
        _, s_ins, _ = find(sam, proc, im, "insect", 0.5)
        res["insect_on_orchid"] = int(len(s_ins) > 0)
    m, s, b = find(sam, proc, im, "insect" if r["group"] == "insect" else "flower", 0.5)
    if len(m):
        i = int(np.argmax(m.reshape(len(m), -1).sum(1))); x0, y0, x1, y1 = b[i]
        px, py = 0.15 * (x1 - x0), 0.15 * (y1 - y0)
        box = (max(0, x0 - px), max(0, y0 - py), min(W, x1 + px), min(H, y1 + py))
        f = "crops/" + r["file"]; os.makedirs(os.path.dirname(f), exist_ok=True)
        im.crop(tuple(int(v) for v in box)).save(f, quality=92); res["crop"] = f
    out.append(res)
    if k % 200 == 0:
        print(k, flush=True)
with open("crops.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print("DONE", len(out), sum(o["insect_on_orchid"] for o in out), sum(bool(o["crop"]) for o in out), flush=True)
