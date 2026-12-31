"""Outline flowers with SAM 3 (prompt: flower) on living photos and on six tiles of each sheet. Needs a GPU.
Run: SAM3=/path/to/sam3 python 3_masks.py   In: pairs.json, img/   Out: mask/, masks.jsonl"""

import json, os, sys, time, signal
import numpy as np, cv2
from PIL import Image
import torch
from transformers import Sam3Model, Sam3Processor


def load():
    model = Sam3Model.from_pretrained(os.environ["SAM3"], dtype=torch.bfloat16).to("cuda").eval()
    return model, Sam3Processor.from_pretrained(os.environ["SAM3"])


def find(model, proc, im, text, threshold):
    """Masks and scores of everything in the picture that fits the text."""
    inputs = proc(images=im, text=text, return_tensors="pt").to("cuda")
    inputs["pixel_values"] = inputs["pixel_values"].to(torch.bfloat16)
    with torch.no_grad():
        out = model(**inputs)
    r = proc.post_process_instance_segmentation(
        out, threshold=threshold, mask_threshold=0.5, target_sizes=[im.size[::-1]]
    )[0]
    return [m.bool().cpu().numpy() for m in r["masks"]], [float(q) for q in r["scores"]]


signal.signal(signal.SIGALRM, lambda *_: (print("walltime guard", flush=True), sys.exit(2)))
signal.alarm(3000)
out = "masks.jsonl"
done = {json.loads(l)["file"] for l in open(out)} if os.path.exists(out) else set()
os.makedirs("mask", exist_ok=True)
F = []
for r in json.load(open("pairs.json")):
    if os.path.exists(f"img/{r['sheet']}_s.jpg"):
        F += [
            (r["sheet"], f"{r['sheet']}_{k}.jpg")
            for k in ("s", "l0", "l1", "l2")
            if os.path.exists(f"img/{r['sheet']}_{k}.jpg")
        ]
F = [x for x in F if x[1] not in done]
print("pictures", len(F), flush=True)
sam, proc = load()
t = time.time()
g = open(out, "a")
for n, (s, f) in enumerate(F):
    im = Image.open("img/" + f).convert("RGB")
    W, H = im.size
    M = np.zeros((H, W), np.uint8)
    S = []
    k = 0
    tiles = [(0, 0, W, H)]
    if f.endswith("_s.jpg"):
        c, rr = (2, 3) if H >= W else (3, 2)
        w, h = int(W / c * 1.12), int(H / rr * 1.12)
        tiles = [
            (min(int(i * W / c), W - w), min(int(j * H / rr), H - h))
            for j in range(rr)
            for i in range(c)
        ]
        tiles = [(x, y, x + w, y + h) for x, y in tiles]
    for b in tiles:
        m, sc = find(sam, proc, im.crop(b), "flower", 0.5)
        for a, q in zip(m, sc):
            if a.mean() < 0.6:
                k += 1
                S.append(round(float(q), 2))
                M[b[1] : b[3], b[0] : b[2]][a] = np.maximum(
                    M[b[1] : b[3], b[0] : b[2]][a], int(q * 100)
                )
    cv2.imwrite("mask/" + f.replace(".jpg", ".png"), M)
    g.write(
        json.dumps(
            dict(
                file=f,
                sheet=s,
                n=k,
                scores=sorted(S)[::-1][:20],
                px=int((M > 0).sum()),
                size=[W, H],
            )
        )
        + "\n"
    )
    g.flush()
    if n % 100 == 0:
        print(n, round(time.time() - t), flush=True)
print("DONE", len(F), round(time.time() - t), flush=True)
