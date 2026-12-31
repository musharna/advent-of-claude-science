"""Petal color of each picture (Lab): inside the outline, drop green, split into 3 color groups, take the largest.
Also draws numbered tiles of every outline, one picture at a time, for the checkers.
Run: python 4_petals.py   In: masks.jsonl, img/, mask/   Out: colors.json, check/"""

import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[v] = "1"
import json, random, multiprocessing as mp
import numpy as np, cv2

cv2.setNumThreads(1)


def parts(f):
    im = cv2.imread("img/" + f)
    m = cv2.imread("mask/" + f.replace(".jpg", ".png"), 0)
    if im is None or m is None or m.shape != im.shape[:2]:
        return None
    L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    n, lb, st, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8))
    keep = np.zeros(m.shape, np.uint8)
    boxes = []
    for k in range(1, n):
        x, y, w, h, a = st[k]
        if a < (80 if "_s" in f else 300):
            continue
        q = L[y : y + h, x : x + w][lb[y : y + h, x : x + w] == k]
        C = np.hypot(q[:, 1], q[:, 2])
        if "_s" in f and np.median(C) < 9 and q[:, 0].std() > 22:
            continue  # printed logo
        keep[lb == k] = 1
        boxes.append((a, x, y, w, h))
    return im, L, keep, sorted(boxes)[::-1]


def color(f):
    r = parts(f)
    if r is None or not r[3]:
        return f, None
    im, L, keep, b = r
    e = cv2.erode(keep, np.ones((3, 3)))
    e = e if e.sum() > 150 else keep
    q = L[e > 0]
    C = np.hypot(q[:, 1], q[:, 2])
    h = np.degrees(np.arctan2(q[:, 2], q[:, 1])) % 360
    g = (h > 92) & (h < 170) & (C > 8) & ((h > 115) | ((C < 42) & (q[:, 0] < 72)))
    q2 = q[~g]
    if len(q2) < 150:
        return f, None
    q2 = q2[np.random.default_rng(0).choice(len(q2), min(len(q2), 20000), False)]
    cv2.setRNGSeed(1)
    _, lab, ctr = cv2.kmeans(q2.astype(np.float32), 3, None, (3, 60, 0.1), 4, cv2.KMEANS_PP_CENTERS)
    c = np.bincount(lab.ravel(), minlength=3)
    k = int(c.argmax())
    return f, dict(
        lab=np.median(q2[lab.ravel() == k], 0).round(2).tolist(),
        share=round(float(c[k] / c.sum()), 2),
        px=int(e.sum()),
        green=round(float(g.mean()), 2),
        blobs=len(b),
    )


def tile(f):
    r = parts(f)
    if r is None or not r[3]:
        return None
    im, _, keep, b = r
    H, W = im.shape[:2]
    c, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    im2 = im.copy()
    cv2.drawContours(im2, c, -1, (0, 0, 255), max(1, max(H, W) // 500))
    views = [] if "_s" in f else [im2]
    for a, x, y, w, h in b[: 3 if "_s" in f else 1]:
        p = int(0.3 * max(w, h)) + 8
        views.append(im2[max(0, y - p) : y + h + p, max(0, x - p) : x + w + p])
    for v in views:
        z = min(200 / v.shape[1], 200 / v.shape[0])
        v = cv2.resize(
            v, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC
        )
        o = np.full((204, 204, 3), 40, np.uint8)
        o[: v.shape[0], : v.shape[1]] = v
        out.append(o)
    while len(out) < (3 if "_s" in f else 2):
        out.append(np.full((204, 204, 3), 40, np.uint8))
    return np.hstack(out)


if __name__ == "__main__":
    F = [json.loads(l)["file"] for l in open("masks.jsonl")]
    with mp.get_context("spawn").Pool(6) as q:
        C = dict(q.map(color, F, chunksize=8))
    json.dump(C, open("colors.json", "w"))
    ok = {f for f, c in C.items() if c}
    S = {}
    for f in ok:
        S.setdefault(f.split("_")[0], set()).add(f)
    both = [s for s, v in S.items() if s + "_s.jpg" in v and len(v) > 1]
    print("pictures", len(F), "with petals", len(ok), "sheets with petals in both", len(both))
    os.makedirs("check", exist_ok=True)
    rng = random.Random(23)
    for kind, fs, cols, rows in (
        ("sheet", [s + "_s.jpg" for s in both], 3, 8),
        ("living", [f for s in both for f in S[s] if "_s" not in f], 4, 8),
    ):
        fs = sorted(fs)
        rng.shuffle(fs)
        json.dump(fs, open(f"check/{kind}.json", "w"))
        with mp.get_context("spawn").Pool(6) as q:
            T = q.map(tile, fs, chunksize=8)
        n = cols * rows
        for p in range(0, len(fs), n):
            t = T[p : p + n]
            w = t[0].shape[1]
            pg = np.zeros((rows * 226, cols * (w + 8), 3), np.uint8)
            for k, x in enumerate(t):
                y0, x0 = (k // cols) * 226, (k % cols) * (w + 8)
                pg[y0 + 20 : y0 + 224, x0 : x0 + w] = x
                cv2.putText(pg, str(p + k), (x0 + 4, y0 + 15), 0, 0.55, (255, 255, 255), 1)
            cv2.imwrite(f"check/{kind}_{p // n:02d}.jpg", pg, [1, 88])
        print(kind, "tiles", len(fs), "pages", -(-len(fs) // n))
