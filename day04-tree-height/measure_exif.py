# R3c (11-02, memory grill_tall_height_photos 'AMENDMENT R3c'): measure.py + EXIF transpose on load, nothing else.
# REFERENCE: memory grill_tall_height_photos_2026-11-02.md "Instrument" + "Invariance FIRST" (frozen before this ran)
"""Per-photo plant height from SAM 3 masks + the MoGe-2 metric point map (desktop GPU, one job).
For every IMG_DIR/*.jpg:
  - SAM 3 "<PROMPT>" (default tree) and "person" instances (threshold 0.5);
  - MoGe-2 (Ruicheng/moge-2-vitl-normal, MIT) points/depth/intrinsics;
  - main instance = largest-area plant mask; usable = top and bottom >= 2% inside the frame,
    area >= 5% of the image, no other plant instance >= 50% of its area;
  - h3d (PRIMARY) = distance between the median 3D point of the mask's bottom 3% rows and of
    its top 3% rows (finite MoGe points only); hplane (SECONDARY) = Z_base x pixel extent / fy;
  - persons fully in frame (top/bottom >= 2% inside) get the same h3d (mechanism control I7).
For usable photos it also reruns the whole pipeline on: x0.5 downsample, and a border crop
that keeps the mask whole (cuts 10-25% of each free margin, seeded per photo).
No reference height is read here. Writes OUT_DIR/heights.csv and OUT_DIR/qc/*.jpg (first 40 usable).
usage (desktop, assetgen env, python -s, PYTHONPATH=~/pylibs/moge:<_sam3 dir>): measure.py IMG_DIR OUT_DIR"""

import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(4 * 3600)

import csv
import os
import random
import time
import zlib
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps

from _sam3 import find, load  # noqa: E402
from moge.model.v2 import MoGeModel  # noqa: E402

src, out = Path(sys.argv[1]), Path(sys.argv[2])
(out / "qc").mkdir(parents=True, exist_ok=True)
PROMPT = os.environ.get("PLANT_PROMPT", "tree")
sam, proc = load()
from huggingface_hub import hf_hub_download  # noqa: E402

# jobs run with the Hub offline: weights are pre-fetched into the HF cache
moge_pt = hf_hub_download(
    "Ruicheng/moge-2-vitl-normal", "model.pt", local_files_only=True
)
moge = MoGeModel.from_pretrained(moge_pt).to("cuda").eval()


def band_point(pts, m, rows):
    sel = m.copy()
    sel[~rows] = False
    p = pts[sel]
    p = p[np.isfinite(p).all(1)]
    return np.median(p, 0) if len(p) >= 5 else None


def heights(m, pts, depth, fy):
    ys = np.where(m.any(1))[0]
    y0, y1 = ys.min(), ys.max()
    k = max(1, round(0.03 * (y1 - y0 + 1)))
    r = np.arange(m.shape[0])
    top = band_point(pts, m, (r >= y0) & (r < y0 + k))
    bot = band_point(pts, m, (r > y1 - k) & (r <= y1))
    h3d = (
        float(np.linalg.norm(top - bot))
        if top is not None and bot is not None
        else np.nan
    )
    db = depth[m & ((r > y1 - k) & (r <= y1))[:, None]]
    db = db[np.isfinite(db)]
    hpl = float(np.median(db) * (y1 - y0 + 1) / fy) if len(db) >= 5 else np.nan
    return h3d, hpl, y0, y1


def orient(im):
    """Amendment 11-02 (smoke test, before any reference read): VT photos have EXIF stripped and
    some are stored sideways. Up = the side where SAM 3 "sky" lies (>= 1% of the image, centroid
    >= 5% off-centre); fallback: opposite the "ground" mask. -> (upright image, rot deg CCW, cue);
    cue 'none' = orientation unknown -> the photo is unusable."""
    for text, sign in (("sky", 1), ("ground", -1)):
        masks, _, _ = find(sam, proc, im, text, 0.5)
        if not len(masks):
            continue
        u = masks.any(0)
        if u.mean() < 0.01:
            continue
        yy, xx = np.nonzero(u)
        dx = sign * (xx.mean() / im.width - 0.5)  # > 0: "up" lies to the right
        dy = sign * (yy.mean() / im.height - 0.5)  # > 0: "up" lies at the bottom
        if max(abs(dx), abs(dy)) < 0.05:
            continue
        if abs(dy) >= abs(dx):
            rot = 0 if dy < 0 else 180
        else:
            rot = 90 if dx > 0 else -90  # PIL rotates CCW: right side -> top is +90
        return (im.rotate(rot, expand=True) if rot else im), rot, text
    return im, 0, "none"


def run(im):
    im, rot, cue = orient(im)
    H, W = im.height, im.width
    t = torch.from_numpy(np.asarray(im, np.float32) / 255).permute(2, 0, 1).cuda()
    with torch.no_grad():
        o = moge.infer(t)
    pts, depth = o["points"].float().cpu().numpy(), o["depth"].float().cpu().numpy()
    fy = float(o["intrinsics"][1, 1]) * H
    res = []
    for kind, text in (("plant", PROMPT), ("person", "person")):
        masks, scores, _ = find(sam, proc, im, text, 0.5)
        areas = masks.reshape(len(masks), -1).sum(1) if len(masks) else np.zeros(0)
        order = np.argsort(-areas)
        for rank, i in enumerate(order):
            m = masks[i]
            if kind == "plant" and rank > 0:
                break  # only the main plant instance is measured
            h3d, hpl, y0, y1 = heights(m, pts, depth, fy)
            top_in, bot_in = y0 / H, (H - 1 - y1) / H
            area = areas[i] / (H * W)
            second = (
                float(areas[order[1]] / areas[i])
                if kind == "plant" and len(order) > 1
                else 0.0
            )
            usable = top_in >= 0.02 and bot_in >= 0.02 and cue != "none"
            if kind == "plant":
                usable = usable and area >= 0.05 and second < 0.5
            res.append(
                dict(
                    kind=kind,
                    k=rank,
                    n_inst=len(masks),
                    score=round(float(scores[i]), 3),
                    area_frac=round(area, 4),
                    top_in=round(top_in, 4),
                    bot_in=round(bot_in, 4),
                    second_ratio=round(second, 3),
                    usable=int(usable),
                    h3d=round(h3d, 3),
                    hplane=round(hpl, 3),
                    pix_frac=round((y1 - y0 + 1) / H, 4),
                    fy_px=round(fy, 1),
                    y0=int(y0),
                    y1=int(y1),
                    x0=int(np.where(m.any(0))[0].min()),
                    x1=int(np.where(m.any(0))[0].max()),
                    W=W,
                    H=H,
                    rot=rot,
                    cue=cue,
                )
            )
    return res, im


cols = [
    "photo",
    "variant",
    "kind",
    "k",
    "n_inst",
    "score",
    "area_frac",
    "top_in",
    "bot_in",
    "second_ratio",
    "usable",
    "h3d",
    "hplane",
    "pix_frac",
    "fy_px",
    "y0",
    "y1",
    "x0",
    "x1",
    "W",
    "H",
    "rot",
    "cue",
]
imgs = sorted(src.glob("*.jpg"))
t0, n_qc = time.time(), 0
with open(out / "heights.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for n, p in enumerate(imgs):
        try:
            base, im = run(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))  # R3c: EXIF orientation first
        except Exception as e:  # noqa: BLE001 -- logged per photo; the count is checked downstream
            print(f"ERROR {p.stem} {type(e).__name__}: {e}", flush=True)
            continue
        for r in base:
            w.writerow(dict(r, photo=p.stem, variant="base"))
        main = next((r for r in base if r["kind"] == "plant"), None)
        if main and main["usable"]:
            if n_qc < 40:
                q = im.copy()
                d = ImageDraw.Draw(q)
                d.rectangle(
                    [main["x0"], main["y0"], main["x1"], main["y1"]],
                    outline=(255, 0, 0),
                    width=4,
                )
                d.text(
                    (10, 10),
                    f"h3d {main['h3d']} m  hplane {main['hplane']} m",
                    fill=(255, 0, 0),
                )
                q.thumbnail((640, 640))
                q.save(out / "qc" / f"{p.stem}.jpg")
                n_qc += 1
            half = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
            rng = random.Random(zlib.crc32(p.stem.encode()))
            x0, x1, y0, y1 = main["x0"], main["x1"], main["y0"], main["y1"]
            box = (
                int(x0 * rng.uniform(0.10, 0.25)),
                int(y0 * rng.uniform(0.10, 0.25)),
                im.width - int((im.width - 1 - x1) * rng.uniform(0.10, 0.25)),
                im.height - int((im.height - 1 - y1) * rng.uniform(0.10, 0.25)),
            )
            for var, vim in (("half", half), ("crop", im.crop(box))):
                for r in run(vim)[0]:
                    w.writerow(dict(r, photo=p.stem, variant=var))
        fh.flush()
        print(f"{n + 1}/{len(imgs)} {p.stem} {time.time() - t0:.0f}s", flush=True)
print(f"MEASURE_DONE {len(imgs)}", flush=True)
