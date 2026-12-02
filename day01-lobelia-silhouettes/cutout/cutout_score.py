"""Cut plants from sheet photos (A: BiRefNet via rembg, B: color threshold) and score each hand
silhouette against its sheet's cutout: best rotation, scale and shift, then boundary F1.
Inputs: ../archive/Lobelia Silhouettes/ (silhouettes, Reference Files/ sheet photos).
Outputs: masks/{A,B}/<sheet>.png, out/controls.txt, out/scores.csv, out/null.csv, out/overlays/.
Usage: python cutout_score.py prep|cutout|controls|score|overlays (score needs controls to PASS)"""

import csv
import glob
import os
import re
import signal
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3000)
Image.MAX_IMAGE_PIXELS = None
cv2.setNumThreads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ARCH = os.path.join(HERE, "..", "archive", "Lobelia Silhouettes")
RES = 30.0  # px per cm for scoring; a coarser grid breaks 1 mm stems into fragments
SHEET_CM = 45.0  # nominal image height in cm
TOL = 0.15 * RES  # 1.5 mm
NEAR = 1.0 * RES  # 1 cm neighborhood
EIGHT = np.ones((3, 3), bool)
WORKERS = 8


# ---------- silhouettes ----------
def sil_key(path):
    return re.sub(r"\d*$", "", os.path.splitext(os.path.basename(path))[0])[8:].lower()


def ref_key(path):
    return re.sub(r"(?i)ref$", "", os.path.splitext(os.path.basename(path))[0])[
        8:
    ].lower()


def pairs():
    refs = {
        ref_key(r)[:6]: r
        for r in sorted(glob.glob(os.path.join(ARCH, "Reference Files", "*")))
    }
    out = []
    for s in sorted(glob.glob(os.path.join(ARCH, "Lobelia_*.png"))):
        k = sil_key(s)[:6]
        if k not in refs:
            raise SystemExit(f"no reference sheet for {s}")
        out.append((s, refs[k]))
    return out


def load_sil(path):
    """Plant mask at RES px/cm with the scale bar and its caption removed; height in cm."""
    im = np.array(Image.open(path).convert("RGBA"))
    mask = im[..., 3] > 128
    lab, n = ndi.label(mask, EIGHT)
    objs = ndi.find_objects(lab)
    bars = []
    for i, sl in enumerate(objs, 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        area = int((lab[sl] == i).sum())
        if w >= 50 and w / h >= 15 and area / (w * h) >= 0.9:
            bars.append((i, sl, w))
    if len(bars) != 1:
        raise SystemExit(f"{path}: expected one scale bar, found {len(bars)}")
    bi, bsl, bw = bars[0]
    px_cm = bw / 10.0
    plant = mask.copy()
    plant[lab == bi] = False
    # caption: small pieces sitting just above the bar, inside its width
    y_top, x0, x1 = bsl[0].start, bsl[1].start, bsl[1].stop
    for i, sl in enumerate(objs, 1):
        if i == bi:
            continue
        area = int((lab[sl] == i).sum())
        if (
            area < 0.5 * px_cm**2
            and sl[0].stop <= y_top + 2
            and sl[0].start >= y_top - 1.2 * px_cm
            and sl[1].start >= x0 - 0.5 * px_cm
            and sl[1].stop <= x1 + 0.5 * px_cm
        ):
            plant[lab == i] = False
    ys, xs = np.nonzero(plant)
    plant = plant[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    f = RES / px_cm
    small = cv2.resize(
        plant.astype(np.float32),
        (max(1, round(plant.shape[1] * f)), max(1, round(plant.shape[0] * f))),
        interpolation=cv2.INTER_AREA,
    )
    return small > 0.5, plant.shape[0] / px_cm, px_cm


# ---------- cutouts ----------
def sheet_small(path):
    im = Image.open(path).convert("RGB")
    h = int(round(SHEET_CM * RES))
    w = int(round(im.width * h / im.height))
    return im, (w, h)


def cutout_threshold(im, size):
    a = cv2.resize(np.array(im), size, interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    box = lab[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4].reshape(-1, 3)
    bright = box[box[:, 0] >= np.median(box[:, 0])]
    paper = np.median(bright, axis=0)
    paperlike = np.sqrt(((lab - paper) ** 2).sum(-1)) < 14
    lb, n = ndi.label(paperlike)
    if n == 0:
        raise SystemExit("threshold: no paper found")
    big = 1 + int(np.argmax(ndi.sum(paperlike, lb, range(1, n + 1))))
    sheet = ndi.binary_erosion(
        ndi.binary_fill_holes(lb == big), iterations=int(RES / 4)
    )
    m = sheet & ~paperlike
    lb, n = ndi.label(m, EIGHT)
    if n:
        areas = ndi.sum(m, lb, range(1, n + 1))
        m = np.isin(lb, 1 + np.nonzero(areas >= 0.1 * RES**2)[0])
    return m


def cmd_cutout():
    from rembg import new_session, remove

    sess = new_session("birefnet-general")
    os.makedirs(os.path.join(HERE, "masks", "A"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "masks", "B"), exist_ok=True)
    for ref in sorted({r for _, r in pairs()}):
        key = ref_key(ref)
        im, size = sheet_small(ref)
        a = np.array(remove(im, session=sess, only_mask=True))
        a = (
            cv2.resize(a.astype(np.float32) / 255, size, interpolation=cv2.INTER_AREA)
            > 0.5
        )
        b = cutout_threshold(im, size)
        for tag, m in (("A", a), ("B", b)):
            Image.fromarray((m * 255).astype(np.uint8)).save(
                os.path.join(HERE, "masks", tag, key + ".png")
            )
        print(
            key,
            size,
            "A area cm2 %.0f" % (a.sum() / RES**2),
            "B area cm2 %.0f" % (b.sum() / RES**2),
            flush=True,
        )


def load_cut(tag, key):
    return np.array(Image.open(os.path.join(HERE, "masks", tag, key + ".png"))) > 127


# ---------- placement + score ----------
def warp(S, theta, s):
    """Rotate by theta degrees and scale by s about the center; returns float image."""
    h, w = S.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), theta, s)
    c, si = abs(M[0, 0]), abs(M[0, 1])
    W, H = int(np.ceil(w * c + h * si)) + 2, int(np.ceil(w * si + h * c)) + 2
    M[0, 2] += W / 2 - w / 2
    M[1, 2] += H / 2 - h / 2
    return cv2.warpAffine(S, M, (W, H), flags=cv2.INTER_LINEAR)


def _disk(r):
    k = int(max(1, round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))


def kernel(T, near, thr=0.3, gap=1.0):
    """Reward cutout under the silhouette; penalize cutout between `gap` and `near` px outside it."""
    b = (T > thr).astype(np.uint8)
    ring = cv2.dilate(b, _disk(near)) - cv2.dilate(b, _disk(gap))
    return (T - 0.5 * ring.astype(np.float32)).astype(np.float32), float(T.sum())


def maxpool(a, k):
    h, w = a.shape
    H, W = -(-h // k) * k, -(-w // k) * k
    p = np.zeros((H, W), np.float32)
    p[:h, :w] = a
    return p.reshape(H // k, k, W // k, k).max(axis=(1, 3))


def f1_at(T, M, top, left):
    """Boundary-tolerant F1 of placed silhouette T (bool) against cutout M (bool)."""
    th, tw = T.shape
    m = int(np.ceil(NEAR)) + 2
    H, W = M.shape
    canvas_T = np.zeros((th + 2 * m, tw + 2 * m), np.uint8)
    canvas_T[m : m + th, m : m + tw] = T
    canvas_M = np.zeros_like(canvas_T)
    y0, x0 = top - m, left - m
    ys0, xs0 = max(0, y0), max(0, x0)
    ys1, xs1 = min(H, y0 + canvas_T.shape[0]), min(W, x0 + canvas_T.shape[1])
    if ys1 > ys0 and xs1 > xs0:
        canvas_M[ys0 - y0 : ys1 - y0, xs0 - x0 : xs1 - x0] = M[ys0:ys1, xs0:xs1]
    if canvas_T.sum() == 0:
        return 0.0, 0.0, 0.0
    dM = cv2.distanceTransform(1 - canvas_M, cv2.DIST_L2, 5)
    dT = cv2.distanceTransform(1 - canvas_T, cv2.DIST_L2, 5)
    rec = float((dM[canvas_T > 0] <= TOL).mean())
    near = (canvas_M > 0) & (dT <= NEAR)
    prec = float((dT[near] <= TOL).mean()) if near.any() else 0.0
    f = 2 * rec * prec / (rec + prec) if rec + prec > 0 else 0.0
    return f, rec, prec


def _local(Sf, Mf, theta, s, cy, cx, win):
    """Best shift within +-win px of center (cy, cx) for one rotation and scale."""
    T = warp(Sf, theta, s)
    K, area = kernel(T, NEAR, gap=np.ceil(TOL))
    if area < 1:
        return None
    th, tw = T.shape
    y0, x0 = int(round(cy - th / 2)) - win, int(round(cx - tw / 2)) - win
    crop = np.zeros((th + 2 * win, tw + 2 * win), np.float32)
    ys0, xs0 = max(0, y0), max(0, x0)
    ys1, xs1 = (
        min(Mf.shape[0], y0 + crop.shape[0]),
        min(Mf.shape[1], x0 + crop.shape[1]),
    )
    if ys1 <= ys0 or xs1 <= xs0:
        return None
    crop[ys0 - y0 : ys1 - y0, xs0 - x0 : xs1 - x0] = Mf[ys0:ys1, xs0:xs1]
    R = cv2.matchTemplate(crop, K, cv2.TM_CCORR)
    y, x = np.unravel_index(int(np.argmax(R)), R.shape)
    top, left = y0 + y, x0 + x
    return (float(R[y, x]) / area, float(theta), float(s), top + th / 2, left + tw / 2)


def register(S, M):
    """Best rotation + scale + shift of silhouette S onto cutout M. Returns dict."""
    zero = dict(f1=0.0, recall=0.0, precision=0.0, theta=0.0, scale=1.0, top=0, left=0)
    if M.sum() == 0:
        return zero
    Sf = S.astype(np.float32)
    Mf = M.astype(np.float32)
    DS = 6
    Mc = cv2.dilate(maxpool(Mf, DS), np.ones((3, 3), np.uint8))
    # coarse: every rotation (2 degree steps) and scale; the kernel is built at full
    # resolution and then shrunk, so a thin plant keeps its penalty ring
    cands = []
    Sc = maxpool(Sf, DS)
    for s in np.linspace(0.7, 1.3, 9):
        for theta in range(0, 360, 2):
            T = warp(Sc, theta, s)
            Kc, area = kernel(T, NEAR / DS, thr=0.05, gap=2)
            if area < 0.5:
                continue
            th, tw = T.shape
            Mp = np.pad(Mc, ((th, th), (tw, tw)))
            R = cv2.matchTemplate(Mp, Kc, cv2.TM_CCORR)
            y, x = np.unravel_index(int(np.argmax(R)), R.shape)
            cy, cx = (y - th + th / 2) * DS, (x - tw + tw / 2) * DS
            cands.append((float(R[y, x]) / area, float(theta), float(s), cy, cx))
    cands.sort(reverse=True)
    # fine: full resolution around the best coarse candidates
    fine = []
    for _, theta0, s0, cy, cx in cands[:6]:
        for s in (s0 - 0.05, s0 - 0.025, s0, s0 + 0.025, s0 + 0.05):
            for dth in (-3, -2, -1, 0, 1, 2, 3):
                r = _local(Sf, Mf, theta0 + dth, s, cy, cx, 16)
                if r:
                    fine.append(r)
    fine.sort(reverse=True)
    # polish the best three: small steps in rotation, then scale, twice over
    best = None
    for cur in fine[:3]:
        for _ in range(2):
            for dth in (-0.75, -0.5, -0.25, 0.25, 0.5, 0.75):
                r = _local(Sf, Mf, cur[1] + dth, cur[2], cur[3], cur[4], 4)
                if r and r[0] > cur[0]:
                    cur = r
            for ds in (-0.016, -0.012, -0.008, -0.004, 0.004, 0.008, 0.012, 0.016):
                r = _local(Sf, Mf, cur[1], cur[2] + ds, cur[3], cur[4], 4)
                if r and r[0] > cur[0]:
                    cur = r
        _, theta, s, cy, cx = cur
        T = warp(Sf, theta, s) > 0.5
        top, left = int(round(cy - T.shape[0] / 2)), int(round(cx - T.shape[1] / 2))
        f, rec, prec = f1_at(T, M, top, left)
        if best is None or f > best["f1"]:
            best = dict(
                f1=f,
                recall=rec,
                precision=prec,
                theta=float(theta % 360),
                scale=float(s),
                top=top,
                left=left,
            )
    return best or zero


# ---------- controls ----------
def plant_on_canvas(S, theta, s, distractor, fold=False):
    if fold:
        S = folded(S)
    canvas = np.zeros((int(50 * RES), int(50 * RES)), bool)

    def put(mask, cy, cx):
        h, w = mask.shape
        y0, x0 = int(cy - h / 2), int(cx - w / 2)
        ys0, xs0, ys1, xs1 = (
            max(0, y0),
            max(0, x0),
            min(canvas.shape[0], y0 + h),
            min(canvas.shape[1], x0 + w),
        )
        canvas[ys0:ys1, xs0:xs1] |= mask[ys0 - y0 : ys1 - y0, xs0 - x0 : xs1 - x0]

    put(warp(S.astype(np.float32), theta, s) > 0.5, 25 * RES, 16 * RES)
    put(warp(distractor.astype(np.float32), 200, 1.0) > 0.5, 21 * RES, 39 * RES)
    canvas[int(40 * RES) : int(45 * RES), int(38 * RES) : int(46 * RES)] = True  # label
    return canvas


def folded(S):
    """Snap the lower 40% of the plant and swing it 140 degrees about the break."""
    h, w = S.shape
    cut = int(0.6 * h)
    xs = np.nonzero(S[cut])[0]
    if len(xs) == 0:
        raise SystemExit("fold control: no stem at the cut row")
    px = float(xs.mean())
    pad = h
    big = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    upper, lower = big.copy(), big.copy()
    upper[pad : pad + cut, pad : pad + w] = S[:cut]
    lower[pad + cut : pad + h, pad : pad + w] = S[cut:]
    M = cv2.getRotationMatrix2D((pad + px, pad + cut), 140, 1.0)
    lower = cv2.warpAffine(
        lower, M, (big.shape[1], big.shape[0]), flags=cv2.INTER_LINEAR
    )
    out = (upper > 0.5) | (lower > 0.5)
    ys, xs = np.nonzero(out)
    return out[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


def _control_job(args):
    name, S, D, theta, s, fold, empty = args
    canvas = plant_on_canvas(S, theta, s, D, fold=fold)
    if empty:
        canvas[:] = False
    r = register(S, canvas)
    r.update(name=name, true_theta=theta, true_scale=s, fold=fold, empty=empty)
    return r


def cmd_controls():
    sils = [(os.path.basename(p)[8:-4],) + load_sil(p) for p, _ in pairs()]
    ok35 = [t for t in sils if t[2] <= 35]
    small = min(ok35, key=lambda t: t[2])
    rest = [t for t in ok35 if t[0] != small[0]]
    thin = min(rest, key=lambda t: t[1].sum() / t[1].shape[0])
    leafy = max(rest, key=lambda t: t[1].sum() / t[1].shape[0])
    picks = []
    for t in (thin, leafy, small):
        if t[0] not in [p[0] for p in picks]:
            picks.append(t)
    if len(picks) != 3:
        raise SystemExit("controls: the three picks are not distinct")
    truths = [(325, 0.9), (20, 1.1), (75, 1.0)]
    jobs = []
    for (name, S, hcm, _), (theta, s) in zip(picks, truths):
        D = next(
            t[1] for t in ok35 if t[0] != name and t[0] not in [p[0] for p in picks]
        )
        jobs.append((name, S, D, theta, s, False, False))
        jobs.append((name, S, D, theta, s, True, False))
        jobs.append((name, S, D, theta, s, False, True))
    with Pool(min(WORKERS, len(jobs))) as pool:
        res = pool.map(_control_job, jobs)
    lines, fail = [], []
    for r in res:
        dth = abs((r["theta"] - r["true_theta"] + 180) % 360 - 180)
        kind = "empty" if r["empty"] else ("fold" if r["fold"] else "plant")
        lines.append(
            f"{kind:5s} {r['name']:18s} F1={r['f1']:.3f} rec={r['recall']:.3f} prec={r['precision']:.3f} "
            f"theta={r['theta']:.0f} (true {r['true_theta']}) scale={r['scale']:.3f} (true {r['true_scale']})"
        )
        if kind == "plant" and not (r["f1"] >= 0.95 and dth <= 3):
            fail.append(
                f"control 1 failed for {r['name']}: F1 {r['f1']:.3f}, rotation off by {dth:.0f}"
            )
        if kind == "fold" and not r["f1"] < 0.85:
            fail.append(
                f"control 2 failed for {r['name']}: folded plant still scores {r['f1']:.3f}"
            )
        if kind == "empty" and r["f1"] != 0.0:
            fail.append(
                f"control 4 failed for {r['name']}: empty cutout scores {r['f1']:.3f}"
            )
    n = dict(plant=0, fold=0, empty=0)
    for r in res:
        n["empty" if r["empty"] else ("fold" if r["fold"] else "plant")] += 1
    if n != dict(plant=3, fold=3, empty=3):
        fail.append(f"controls ran the wrong number of cases: {n}")
    verdict = "PASS" if not fail else "FAIL"
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with open(os.path.join(HERE, "out", "controls.txt"), "w") as fh:
        fh.write("\n".join(lines + fail + [verdict]) + "\n")
    print("\n".join(lines + fail + [verdict]))
    if fail:
        sys.exit(1)


# ---------- real scores ----------
_SIL = {}


def _score_job(args):
    name, spath, key, tag, kind = args
    if spath not in _SIL:
        _SIL[spath] = load_sil(spath)
    S, hcm, px_cm = _SIL[spath]
    r = register(S, load_cut(tag, key))
    r.update(name=name, sheet=key, method=tag, kind=kind, height_cm=round(hcm, 1))
    return r


def cmd_score():
    ctl = os.path.join(HERE, "out", "controls.txt")
    if not os.path.exists(ctl) or open(ctl).read().strip().splitlines()[-1] != "PASS":
        raise SystemExit("score: controls have not passed; run `controls` first")
    ps = pairs()
    keys = sorted({ref_key(r) for _, r in ps})
    rng = np.random.default_rng(20261201)
    jobs = []
    for spath, ref in ps:
        name, key = os.path.basename(spath)[8:-4], ref_key(ref)
        others = [k for k in keys if k != key]
        wrong = list(rng.choice(others, 5, replace=False))
        for tag in ("A", "B"):
            jobs.append((name, spath, key, tag, "real"))
            for k in wrong:
                jobs.append((name, spath, k, tag, "null"))
    with Pool(WORKERS) as pool:
        res = pool.map(_score_job, jobs, chunksize=2)
    cols = [
        "name",
        "sheet",
        "method",
        "kind",
        "height_cm",
        "f1",
        "recall",
        "precision",
        "theta",
        "scale",
        "top",
        "left",
    ]
    for kind, fn in (("real", "scores.csv"), ("null", "null.csv")):
        rows = [r for r in res if r["kind"] == kind]
        with open(os.path.join(HERE, "out", fn), "w", newline="") as fh:
            w = csv.DictWriter(fh, cols)
            w.writeheader()
            w.writerows(rows)
        print(fn, len(rows), "rows")
    if sum(r["kind"] == "real" for r in res) != 2 * len(ps):
        raise SystemExit("score: wrong number of real rows")


def cmd_overlays():
    rows = list(csv.DictReader(open(os.path.join(HERE, "out", "scores.csv"))))
    sp = {os.path.basename(p)[8:-4]: p for p, _ in pairs()}
    os.makedirs(os.path.join(HERE, "out", "overlays"), exist_ok=True)
    for r in rows:
        S, _, _ = load_sil(sp[r["name"]])
        M = load_cut(r["method"], r["sheet"])
        T = warp(S.astype(np.float32), float(r["theta"]), float(r["scale"])) > 0.5
        pad = max(T.shape)
        img = np.full((M.shape[0] + 2 * pad, M.shape[1] + 2 * pad, 3), 255, np.uint8)
        img[pad:-pad, pad:-pad][M] = (150, 150, 150)
        top, left = int(r["top"]) + pad, int(r["left"]) + pad
        edge = T & ~ndi.binary_erosion(T)
        sub = img[top : top + T.shape[0], left : left + T.shape[1]]
        sub[T[: sub.shape[0], : sub.shape[1]]] = (
            sub[T[: sub.shape[0], : sub.shape[1]]] * 0.5 + np.array([255, 120, 0]) * 0.5
        ).astype(np.uint8)
        sub[edge[: sub.shape[0], : sub.shape[1]]] = (200, 0, 0)
        ys, xs = np.nonzero((img != 255).any(-1))
        img = img[
            max(0, ys.min() - 5) : ys.max() + 5, max(0, xs.min() - 5) : xs.max() + 5
        ]
        Image.fromarray(img).save(
            os.path.join(HERE, "out", "overlays", f"{r['name']}_{r['method']}.png")
        )
    print("overlays", len(rows))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prep":
        for p, r in pairs():
            S, hcm, px = load_sil(p)
            print(
                f"{os.path.basename(p)[8:-4]:20s} {ref_key(r):18s} {hcm:6.1f} cm  {px:5.1f} px/cm  {S.shape}"
            )
    elif cmd == "cutout":
        cmd_cutout()
    elif cmd == "controls":
        cmd_controls()
    elif cmd == "score":
        cmd_score()
    elif cmd == "overlays":
        cmd_overlays()
    else:
        raise SystemExit(__doc__)
