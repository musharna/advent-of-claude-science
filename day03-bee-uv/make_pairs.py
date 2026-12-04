"""Builds aligned visible/UV photo pairs: splits Commons comparison panels at white gutters, takes
uv4plants pairs as they are, aligns visible to UV by ECC (affine) on blurred gradient magnitude.
Inputs: raw/commons/*, raw/commons_files.csv, raw/uv4plants/*. Outputs: pairs/<id>_{vis,uv}.png,
pairs/pairs.csv (id, source, genus, alignment, license, author). Usage: python make_pairs.py"""

import csv
import glob
import os
import re

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = (
    "Asclepias_subverticillata_ultraviolet",
    "Aster_Aglow",
    "_cropped",  # single images, fluorescence, duplicate crop
    "Polypodium",  # a fern, not a flower
    "Dandelion-SAD",  # half-and-half "bee view" rendering, not a photo pair
    "Penstemon_strictus",  # UV-induced fluorescence
    "Image_UV_de_deux",  # two UV photos, no visible photo
    "Mimulus_nectar_guide",  # visible and UV photos are different views of the flower
    "Ultra_Violet_Photography",  # UV fluorescence art photo
    "Vis_o_de_Abelha",  # single false-color image
    "comparison_Vis_UV.jpg",  # two-panel repeat of the Wild Strawberry Vis UV IR file
)
# genus by file name (several titles start with a common name); first match wins
GENUS = [
    ("Mammillaria", "mammillaria"),
    ("Bellis", "bellis"),
    ("Fragaria", "fragaria"),
    ("Glechoma", "glechoma"),
    ("Geranium", "geranium"),
    ("Forget-me-not", "myosotis"),
    ("Pilosella", "pilosella"),
    ("Meconopsis", "meconopsis"),
    ("Pansy", "viola"),
    ("Hemerocallis", "hemerocallis"),
    ("Michaelmas", "aster"),
    ("Dandelion", "taraxacum"),
    ("Mimulus", "mimulus"),
    ("Penstemon", "penstemon"),
]


def panels(im):
    """Panels of a comparison image, split where a whole row (or column) is near-white."""
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(float)
    for axis in (1, 0):  # rows first (stacked panels), then columns
        white = g.min(axis=axis) > 235
        runs, start = [], None
        for i, w in enumerate(list(white) + [True]):
            if not w and start is None:
                start = i
            if w and start is not None:
                if i - start > 40:
                    runs.append((start, i))
                start = None
        if len(runs) >= 2:
            out = []
            for a, b in runs:
                p = im[a:b] if axis == 1 else im[:, a:b]
                # trim white margins on the other axis
                pg = cv2.cvtColor(p, cv2.COLOR_RGB2GRAY)
                keep = (
                    np.where(pg.min(axis=1 - axis if axis == 1 else 0) <= 235)[0] if False else None
                )
                out.append(p)
            return out
    return [im]


def trim(p):
    g = cv2.cvtColor(p, cv2.COLOR_RGB2GRAY)
    rows = np.where(g.min(axis=1) <= 235)[0]
    cols = np.where(g.min(axis=0) <= 235)[0]
    return p[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1]


def grad(img):
    g = cv2.GaussianBlur(
        cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, (0, 0), 1.5
    )
    m = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return cv2.GaussianBlur(m, (0, 0), 2)


def ncc(a, b, mask=None):
    m = np.ones(a.shape, bool) if mask is None else mask
    x, y = a[m] - a[m].mean(), b[m] - b[m].mean()
    return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-12))


def align(vis, uv):
    """Warp vis onto uv. Returns warped vis, alignment score before and after."""
    gv, gu = grad(vis), grad(uv)
    valid = np.ones(gu.shape, bool)
    before = ncc(gv, gu)
    W = np.eye(2, 3, dtype=np.float32)
    try:
        _, W = cv2.findTransformECC(
            gu,
            gv,
            W,
            cv2.MOTION_AFFINE,
            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6),
            None,
            5,
        )
    except cv2.error:
        return vis, before, before
    h, w = uv.shape[:2]
    warped = cv2.warpAffine(
        vis,
        W,
        (w, h),
        flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_REFLECT,
    )
    valid = (
        cv2.warpAffine(
            np.ones((h, w), np.uint8),
            W,
            (w, h),
            flags=cv2.INTER_NEAREST + cv2.WARP_INVERSE_MAP,
        )
        > 0
    )
    return warped, before, ncc(grad(warped), gu, valid)


def read(path):
    return cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)


def main():
    os.makedirs(os.path.join(HERE, "pairs"), exist_ok=True)
    meta = (
        {r["file"]: r for r in csv.DictReader(open(os.path.join(HERE, "raw", "commons_files.csv")))}
        if os.path.exists(os.path.join(HERE, "raw", "commons_files.csv"))
        else {}
    )
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "raw", "commons", "*"))):
        name = os.path.basename(f)
        if any(s in name for s in SKIP):
            continue
        ps = [trim(p) for p in panels(read(f))]
        if len(ps) != 3:
            print("not 3 panels, left out:", name, len(ps))
            continue
        vis, uv = ps[0], ps[1]
        h, w = min(vis.shape[0], uv.shape[0]), min(vis.shape[1], uv.shape[1])
        vis, uv = vis[:h, :w], uv[:h, :w]
        pid = "c_" + re.sub(r"[^A-Za-z0-9]+", "_", os.path.splitext(name)[0])[:60]
        rows.append((pid, "commons", name, vis, uv, meta.get(name, {})))
    for f in sorted(glob.glob(os.path.join(HERE, "raw", "uv4plants", "*UV.jpg"))):
        name = os.path.basename(f)
        vis, uv = read(f.replace("UV.jpg", ".jpg")), read(f)
        rows.append(
            (
                "u_" + name[:-6],
                "uv4plants",
                name,
                vis,
                uv,
                dict(
                    license="CC BY-SA 4.0",
                    author="Lasse Ylianttila",
                    page="https://www.uv4plants.org/gallery/vis-and-uv-photograph-pairs-flowers/",
                ),
            )
        )
    out = []
    for pid, src, name, vis, uv, m in rows:
        warped, before, after = align(vis, uv)
        cv2.imwrite(
            os.path.join(HERE, "pairs", f"{pid}_vis.png"),
            cv2.cvtColor(warped, cv2.COLOR_RGB2BGR),
        )
        cv2.imwrite(
            os.path.join(HERE, "pairs", f"{pid}_uv.png"),
            cv2.cvtColor(uv, cv2.COLOR_RGB2BGR),
        )
        genus = ""
        if src == "commons":
            genus = next(
                (g for key, g in GENUS if key.lower() in name.lower()),
                re.split(r"[_\-\s]", name)[0].lower(),
            )
        out.append(
            dict(
                id=pid,
                source=src,
                file=name,
                genus=genus,
                h=uv.shape[0],
                w=uv.shape[1],
                align_before=round(before, 3),
                align_after=round(after, 3),
                license=m.get("license", ""),
                author=m.get("author", ""),
                page=m.get("page", ""),
            )
        )
        print(f"{pid:58s} {uv.shape[1]}x{uv.shape[0]} align {before:.2f} -> {after:.2f}")
    with open(os.path.join(HERE, "pairs", "pairs.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(out[0]))
        wr.writeheader()
        wr.writerows(out)


if __name__ == "__main__":
    main()
