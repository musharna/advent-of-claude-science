"""GPU copy of scripts/embed.py (device from DEV, default cuda; otherwise identical). Embeddings for the manifest photos: OrchidCLIP towers v8 (ViT-L-14) + v9cw05 (BioCLIP-2.5 ViT-H-14 fine-tune),
fused as the app does (concat of L2-normed towers / sqrt 2), and stock BioCLIP 2. App decode: thumbnail to 384 px, then
each model's eval preprocess. Also writes the color-histogram baselines on the same 224 center crop.
Usage (jobd, plantcad2 env): python -s scripts/embed.py data/manifest.csv data/emb.npz"""

import csv
import os
import signal
import sys
import time

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(4 * 3600)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import open_clip
import torch
from PIL import Image

torch.set_num_threads(int(os.environ.get("NT", "8")))
SRC = "/home/mjarnold/collect/deploy_v14/src"
sys.path.insert(0, SRC)
from scripts.score_clip_versions import OpenCLIPEmbedder

BULK = "/mnt/c/advent-bulk/purpurata"
DEV = os.environ.get("DEV", "cuda")
man = list(csv.DictReader(open(sys.argv[1])))
paths = [f"{BULK}/{m['id']}.jpg" for m in man]


def load(p):
    im = Image.open(p).convert("RGB")
    if max(im.size) > 384:
        im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    im.load()
    return im


def crop224(
    im,
):  # same geometry as the CLIP eval preprocess (resize short side 224, center crop)
    w, h = im.size
    s = 224 / min(w, h)
    im = im.resize(
        (max(224, round(w * s)), max(224, round(h * s))), Image.Resampling.BICUBIC
    )
    w, h = im.size
    l, t = (w - 224) // 2, (h - 224) // 2
    return im.crop((l, t, l + 224, t + 224))


def hists(
    im,
):  # B1 global HSV joint hist 12x4x4; B2 same on a 3x3 grid (12x2x2 per cell)
    hsv = np.asarray(crop224(im).convert("HSV")).astype(np.int32)
    H, S, V = hsv[..., 0] * 12 // 256, hsv[..., 1] * 4 // 256, hsv[..., 2] * 4 // 256
    g = np.bincount((H * 16 + S * 4 + V).ravel(), minlength=192).astype(np.float32)
    g /= g.sum()
    cells = []
    for i in range(3):
        for j in range(3):
            sl = (slice(i * 75, i * 75 + 74), slice(j * 75, j * 75 + 74))
            c = np.bincount(
                (H[sl] * 4 + S[sl] // 2 * 2 + V[sl] // 2).ravel(), minlength=48
            ).astype(np.float32)
            cells.append(c / c.sum())
    return g, np.concatenate(cells)


ims, bad = [], []
for i, p in enumerate(paths):
    try:
        ims.append(load(p))
    except Exception as e:
        bad.append((man[i]["id"], repr(e)[:80]))
        ims.append(None)
if len(bad) > 0.02 * len(paths):
    sys.exit(f"FAIL: {len(bad)} unreadable of {len(paths)}: {bad[:5]}")
ok = np.array([im is not None for im in ims])
H1, H2 = zip(
    *[
        hists(im)
        if im is not None
        else (np.zeros(192, np.float32), np.zeros(432, np.float32))
        for im in ims
    ]
)
out = dict(
    id=np.array([m["id"] for m in man]),
    ok=ok,
    hist_global=np.stack(H1),
    hist_grid=np.stack(H2),
)


def dhash(im):  # 64-bit difference hash for near-duplicate (repost / burst) detection
    a = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.BILINEAR), np.int16)
    return np.packbits((a[:, 1:] > a[:, :-1]).ravel())


out["dhash"] = np.stack(
    [dhash(im) if im is not None else np.zeros(8, np.uint8) for im in ims]
)


def run(name, model, pre):
    t0, F = time.time(), None
    with torch.no_grad():
        for b in range(0, len(ims), 32):
            idx = [i for i in range(b, min(b + 32, len(ims))) if ims[i] is not None]
            x = torch.stack([pre(ims[i]) for i in idx]).to(DEV)
            f = torch.nn.functional.normalize(
                model.encode_image(x).float(), dim=-1
            ).cpu().numpy()
            if F is None:
                F = np.zeros((len(ims), f.shape[1]), np.float32)
            F[idx] = f
            if b % 640 == 0:
                print(f"{name} {b}/{len(ims)} {time.time() - t0:.0f}s", flush=True)
    print(f"{name} done {time.time() - t0:.0f}s", flush=True)
    return F


e = OpenCLIPEmbedder("/home/mjarnold/orchid_clip_v8/epoch_5", DEV)
v8 = run("v8", e.model, e.preprocess)
del e
e = OpenCLIPEmbedder("/home/mjarnold/collect/covfix/wise05", DEV)
v9 = run("v9cw05", e.model, e.preprocess)
del e
out["orchidclip"] = np.concatenate([v8, v9], 1) / np.sqrt(2)
m, _, pre = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2")
m.to(DEV).eval()
out["bioclip2"] = run("bioclip2", m, pre)
np.savez(sys.argv[2], **out)
print(f"EMBED_DONE n={len(ims)} unreadable={len(bad)} {bad[:5]}", flush=True)
