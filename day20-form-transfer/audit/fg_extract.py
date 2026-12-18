"""Flower-pixel color features for the Day 20 audit. Mask and bins copied unchanged from the Day 11 audit
(audit-2026-12-16/day11-purpurata-forms/fair_color_cached.py fg_hist, frozen there before any score):
V>=0.18 and not green (hue 65-170 deg with S>=0.2); 18x4x4 HSV hist over the masked 224 center crop + center box,
plus mask fractions (578 d). Also 8 color scalars (flower-pixel means; written before any scoring here).
Usage: python fg_extract.py OUT.npz   (cwd = purpurata-forms; 4 workers)"""

import csv
import json
import signal
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(40 * 60)
BULK = "/mnt/c/advent-bulk/purpurata/"


def load(p):
    im = Image.open(p).convert("RGB")
    if max(im.size) > 384:
        im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    return im


def crop224(im):
    w, h = im.size
    s = 224 / min(w, h)
    im = im.resize(
        (max(224, round(w * s)), max(224, round(h * s))), Image.Resampling.BICUBIC
    )
    w, h = im.size
    l, t = (w - 224) // 2, (h - 224) // 2
    return im.crop((l, t, l + 224, t + 224))


def feats(p):
    try:
        hsv = np.asarray(crop224(load(p)).convert("HSV")).astype(np.int32)
    except Exception as e:  # loud: recorded per row, counted at the end
        sys.stderr.write(f"FAIL {p}: {e!r}\n")
        return None
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    hdeg = H * 360 / 256
    m = (V >= 46) & ~((hdeg >= 65) & (hdeg <= 170) & (S >= 51))
    hb, sb, vb = H * 18 // 256, S * 4 // 256, V * 4 // 256
    code = hb * 16 + sb * 4 + vb

    def h(mask, n=288):
        c = np.bincount(code[mask].ravel(), minlength=n).astype(np.float32)
        return c / max(c.sum(), 1)

    cm = np.zeros_like(m)
    cm[56:168, 56:168] = True
    hist = np.concatenate([h(m), h(m & cm), [m.mean(), (m & cm).sum() / cm.sum()]])
    # scalars over flower pixels (center box): S-weighted hue vector, mean S, mean V, white / blue-violet / red-magenta fractions
    mm = m & cm if (m & cm).sum() > 50 else m
    if mm.sum() == 0:
        mm = np.ones_like(m)
    s, v, hr = S[mm] / 255, V[mm] / 255, np.deg2rad(hdeg[mm])
    hd = hdeg[mm]
    sc = [
        np.mean(s * np.cos(hr)),
        np.mean(s * np.sin(hr)),
        s.mean(),
        v.mean(),
        np.mean((s < 0.15) & (v > 0.6)),
        np.mean((hd >= 200) & (hd < 285) & (s >= 0.15)),
        np.mean(((hd >= 285) | (hd < 20)) & (s >= 0.35) & (v < 0.75)),
        np.mean(((hd >= 285) | (hd < 20)) & (s >= 0.15)),
    ]
    return np.concatenate([hist, sc]).astype(np.float32)


if __name__ == "__main__":
    man = list(csv.DictReader(open("data/manifest_U2b.csv")))
    RB = json.load(open("results/results_U2bB.json"))["primary"]
    ALL = sorted(set(RB["lipcolor"]["_idx"]) | set(RB["petal"]["_idx"]))
    tr_ids = [man[i]["id"] for i in ALL]
    T = list(csv.DictReader(open("transfer/data/manifest.csv")))
    te_ids = [t["flickr_id"] for t in T]
    paths = [BULK + i + ".jpg" for i in tr_ids] + [
        BULK + "transfer/" + i + ".jpg" for i in te_ids
    ]
    with Pool(4) as pool:
        out = pool.map(feats, paths, chunksize=32)
    bad = [p for p, o in zip(paths, out) if o is None]
    print("failed", len(bad), bad[:5], flush=True)
    dim = next(o for o in out if o is not None).shape[0]
    F = np.stack(
        [o if o is not None else np.full(dim, np.nan, np.float32) for o in out]
    )
    n = len(tr_ids)
    np.savez(
        sys.argv[1],
        tr_i=np.array(ALL),
        tr=F[:n],
        te_id=np.array([t["id"] for t in T]),
        te=F[n:],
    )
    print("done", F.shape)
