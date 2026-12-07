"""Digitizes the savanna reflectance plots: axis scale from OCR'd tick labels, one curve per legend entry
traced by its color. Inputs: raw/savanna/curves/*.png (or files given). Outputs: out/spectra/curves.csv
(plot, part, color, nm, refl), out/spectra/axes.csv. Usage: python digitize.py [png ...]"""

import csv
import glob
import os
import re
import sys

import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("DIGITIZE_OUT", os.path.join(HERE, "out", "spectra"))
NM = np.arange(300, 701)
ocr = RapidOCR()
PALETTE = [
    ("red", (197, 29, 43)),
    ("blue", (22, 8, 182)),
    ("green", (37, 85, 33)),
    ("orange", (218, 181, 68)),
    ("purple", (133, 62, 179)),
    ("black", (5, 5, 5)),
]
NO_LEGEND = {
    "p07_y405": ["red", "blue", "green"],
    "p10_y179": ["red", "blue", "green", "orange"],
    "p10_y519": ["red", "blue", "green"],
}


def frame(g):
    d = g < 200
    H, W = g.shape
    x0 = 25 + int(np.argmax(d[:, 25:70].sum(0)))
    x1 = W - 60 + int(np.argmax(d[:, W - 60 :].sum(0)))
    y0 = int(np.argmax(d[: H // 2, x0 + 5 : x1 - 5].sum(1)))
    y1 = H // 2 + int(np.argmax(d[H // 2 :, x0 + 5 : x1 - 5].sum(1)))
    return x0, x1, y0, y1


def numbers(res, pos):
    """(value, pixel position) for OCR results that are plain numbers."""
    out = []
    for box, text, _ in res or []:
        t = text.strip().replace("O", "0").replace("o", "0")
        if re.fullmatch(r"\d{1,3}", t):
            out.append((float(t), pos(box)))
    return out


def fit_axis(pairs):
    """Linear pixel->value fit; drops the worst label while the max residual exceeds 2 px."""
    pairs = list(pairs)
    while len(pairs) >= 3:
        v, p = np.array(pairs).T
        b, a = np.polyfit(p, v, 1)
        res = np.abs((v - a) / b - p)
        if res.max() <= 2:
            return a, b, len(pairs)
        pairs.pop(int(np.argmax(res)))
    return None


def axes(g, x0, x1, y0, y1):
    H, W = g.shape
    lab = np.asarray(
        Image.fromarray(g[:, : x0 - 7].astype(np.uint8))
        .rotate(-90, expand=True)
        .convert("RGB")
    )
    ys = numbers(ocr(lab)[0], lambda b: H - 1 - np.mean([q[0] for q in b]))
    bot = np.asarray(Image.fromarray(g[y1 + 3 :, :].astype(np.uint8)).convert("RGB"))
    xs = numbers(ocr(bot)[0], lambda b: np.mean([q[0] for q in b]))
    return fit_axis(xs), fit_axis(ys), ys, xs


def legend(rgb, x0, x1, y0, y1):
    """Legend entries inside the frame: (name, color, box). Color = darkest saturated pixel left of the text."""
    crop = rgb[y0 + 2 : y1 - 2, x0 + 2 : x1 - 2]
    out = []
    for box, text, _ in ocr(crop)[0] or []:
        bx0 = int(min(q[0] for q in box)) + x0 + 2
        by0, by1 = (
            int(min(q[1] for q in box)) + y0 + 2,
            int(max(q[1] for q in box)) + y0 + 2,
        )
        bx1 = int(max(q[0] for q in box)) + x0 + 2
        win = (
            rgb[by0 : by1 + 1, max(bx0 - 22, x0 + 2) : bx0 - 1]
            .reshape(-1, 3)
            .astype(int)
        )
        if len(win) == 0:
            continue
        ink = win[(255 * 3 - win.sum(1)) > 150]
        if len(ink) == 0:
            continue
        col = np.median(ink, 0)
        out.append((text.strip(), col, (bx0 - 24, by0 - 2, bx1 + 2, by1 + 2)))
    return out


def ridges(rgb, x0, x1, y0, y1, boxes):
    """Thin-line pixels (darker than both neighbors 2 px away, vertically or horizontally) and the
    local background color under each."""
    f = rgb.astype(float)
    g = f.mean(2)
    vert = np.zeros(g.shape, bool)
    horz = np.zeros(g.shape, bool)
    for k in (2, 3):  # lines are 1-3 px thick
        vert |= (g < np.roll(g, k, 0) - 8) & (g < np.roll(g, -k, 0) - 8)
        horz |= (g < np.roll(g, k, 1) - 8) & (g < np.roll(g, -k, 1) - 8)
    m = vert | horz
    m[: y0 + 3] = m[y1 - 2 :] = False
    m[:, : x0 + 3] = m[:, x1 - 2 :] = False
    for bx0, by0, bx1, by1 in boxes:
        m[by0:by1, bx0:bx1] = False
    bg_v = (np.roll(f, 4, 0) + np.roll(f, -4, 0)) / 2
    bg_h = (np.roll(f, 4, 1) + np.roll(f, -4, 1)) / 2
    bg = np.where(
        (vert & ~horz)[..., None],
        bg_v,
        np.where(horz[..., None] & ~vert[..., None], bg_h, np.maximum(bg_v, bg_h)),
    )
    return m, f, bg


def assign(m, f, bg, cols):
    """Label each ridge pixel with the legend color whose direction from the background it matches."""
    ys, xs = np.where(m)
    v = f[ys, xs] - bg[ys, xs]
    best = np.full(len(ys), -1)
    score = np.full(len(ys), 0.0)
    for k, c in enumerate(cols):
        u = np.asarray(c, float)[None] - bg[ys, xs]
        nu = np.linalg.norm(u, axis=1) + 1e-6
        cos = (v * u).sum(1) / (np.linalg.norm(v, axis=1) + 1e-6) / nu
        s = (v * u).sum(1) / nu**2
        ok = (cos > score) & (cos > 0.93) & (s > 0.25) & (s < 1.5)
        best[ok], score[ok] = k, cos[ok]
    return ys, xs, best


def track(ys, xs, x0, x1):
    """One row per column from candidate pixels: start where a column has one candidate, follow the
    nearest candidate (jump <= 8 px) both ways; gaps up to 20 columns interpolated."""
    cand = {}
    for y, x in zip(ys, xs):
        cand.setdefault(x, []).append(y)
    rows = np.full(x1 + 1, np.nan)
    if not cand:
        return rows
    singles = [x for x, c in cand.items() if max(c) - min(c) <= 2]
    if not singles:
        return rows
    seed = max(singles, key=lambda x: sum(1 for d in range(-10, 11) if x + d in cand))
    rows[seed] = np.mean(cand[seed])
    for step in (1, -1):
        prev, last = rows[seed], seed
        x = seed + step
        while x0 < x < x1:
            if x in cand:
                c = np.array(cand[x])
                near = c[np.abs(c - prev) <= 8 + abs(x - last) // 4]
                if len(near):
                    # a run of adjacent pixels: take the one nearest the previous row
                    rows[x] = near[np.argmin(np.abs(near - prev))]
                    prev, last = rows[x], x
            x += step
    ok = ~np.isnan(rows)
    idx = np.where(ok)[0]
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= 20:
            rows[a:b] = np.interp(np.arange(a, b), [a, b], [rows[a], rows[b]])
    return rows


def occlusion_fill(curves, tol):
    """A gap in one curve is filled from another curve that is within tol at the gap's edges (it lay
    under that line). A gap touching 300 nm needs only its right edge. Returns {part: (values, source)}."""
    out = {}
    for part, r in curves.items():
        r = r.copy()
        src = np.where(np.isnan(r), "", "traced").astype(object)
        isn = np.isnan(r)
        i = 0
        while i < len(r):
            if not isn[i]:
                i += 1
                continue
            j = i
            while j < len(r) and isn[j]:
                j += 1
            a, b = i - 1, j  # edges (may be out of range)
            for other, q in curves.items():
                if other == part or np.isnan(q[i:j]).any():
                    continue
                ea = a < 0 or abs(r[a] - q[a]) <= tol
                eb = b >= len(r) or abs(r[b] - q[b]) <= tol
                if ea and eb and not (a < 0 and b >= len(r)):
                    r[i:j] = q[i:j]
                    src[i:j] = "under " + other
                    break
            i = j
        out[part] = (r, src)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sys.argv[1:] or sorted(
        glob.glob(os.path.join(HERE, "raw", "savanna", "curves", "*.png"))
    )
    curves, axrows = [], []
    for f in files:
        rgb = np.asarray(Image.open(f).convert("RGB"))
        g = rgb.astype(int).mean(2)
        x0, x1, y0, y1 = frame(g)
        xa, ya, ys, xs = axes(g, x0, x1, y0, y1)
        name = os.path.basename(f)[:-4]
        axrows.append(
            dict(
                plot=name,
                frame=f"{x0},{x1},{y0},{y1}",
                y_labels=" ".join(f"{v:g}@{p:.0f}" for v, p in sorted(ys)),
                x_ok=xa is not None,
                y_ok=ya is not None,
                y_top=round(ya[0] + ya[1] * y0, 1) if ya else "",
                x_a=xa[0] if xa else "",
                x_b=xa[1] if xa else "",
                y_a=ya[0] if ya else "",
                y_b=ya[1] if ya else "",
            )
        )
        if xa is None or ya is None:
            print("axis not read:", name)
            continue
        leg = legend(rgb, x0, x1, y0, y1)
        if not leg:  # three plots print no legend; their line colors were read off the plot by eye
            leg = [
                (f"unlabeled {n}", np.array(dict(PALETTE)[n], float), (0, 0, 0, 0))
                for n in NO_LEGEND[name]
            ]
        boxes = [b for _, _, b in leg]
        m, fimg, bg = ridges(rgb, x0, x1, y0, y1, boxes)
        ys_, xs_, lab = assign(m, fimg, bg, [c for _, c, _ in leg])
        traced = {}
        for k, (part, col, _) in enumerate(leg):
            rows = track(ys_[lab == k], xs_[lab == k], x0, x1)
            px = np.arange(len(rows))
            ok = ~np.isnan(rows)
            nm_px = xa[0] + xa[1] * px[ok]
            refl = ya[0] + ya[1] * rows[ok]
            keep = (nm_px >= 300) & (nm_px <= 700)
            if keep.sum() < 50:
                print("curve not traced:", name, part)
                continue
            r = np.interp(NM, nm_px[keep], refl[keep], left=np.nan, right=np.nan)
            # no value farther than 13 nm (about 20 px) from a traced pixel
            dist = np.abs(NM[:, None] - nm_px[keep][None]).min(1)
            r[dist > 13] = np.nan
            cover = keep.sum() / ((700 - 300) / xa[1])
            traced[part] = (col, cover, r)
        filled = occlusion_fill(
            {p_: v[2] for p_, v in traced.items()}, tol=3 * abs(ya[1])
        )
        for part, (col, cover, r) in traced.items():
            r2, src = filled[part]
            for n, v, s_ in zip(NM, r2, src):
                curves.append(
                    dict(
                        plot=name,
                        part=part,
                        color="#%02x%02x%02x" % tuple(int(c) for c in col),
                        coverage=round(float(cover), 3),
                        nm=int(n),
                        refl=round(float(v), 2),
                        source=s_,
                    )
                )
    with open(os.path.join(OUT, "curves.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(curves[0]))
        w.writeheader()
        w.writerows(curves)
    with open(os.path.join(OUT, "axes.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(axrows[0]))
        w.writeheader()
        w.writerows(axrows)
    print(len(files), "plots,", len({(c["plot"], c["part"]) for c in curves}), "curves")


if __name__ == "__main__":
    main()
