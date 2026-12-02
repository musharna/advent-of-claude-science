"""Unfold each cutout piece with no marks given: main axis = longest skeleton path; each sharp turn is
undone by swinging (variant R) or flipping (variant M) everything past it; scored as in cutout_score.
Inputs: ../cutout/masks/A/<sheet>.png and the hand silhouettes.
Outputs: out/controls.txt, out/virtual_{R,M}/<sheet>.png, out/scores.csv.
Usage: python skeleton.py controls|build|score [NAME ...] (score needs controls to PASS)"""

import csv
import os
import signal
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cutout"))
import cutout_score as d

signal.alarm(3400)
RES = d.RES
W = int(RES)  # 1 cm along the axis, either side of a turn
W2 = int(3 * RES)  # 3 cm baseline that decides whether a turn is a fold
TURN = 60.0  # degrees
MIN_LEN = 5 * RES  # pieces shorter than 5 cm are not unfolded
EIGHT = np.ones((3, 3), bool)


def main_axis(mask):
    """Longest path through the skeleton, as an ordered (n, 2) array of x, y."""
    sk = skeletonize(mask)
    ys, xs = np.nonzero(sk)
    n = len(ys)
    if n < 3:
        return np.zeros((0, 2))
    idx = -np.ones(mask.shape, np.int64)
    idx[ys, xs] = np.arange(n)
    rows, cols, wts = [], [], []
    for dy, dx in ((0, 1), (1, -1), (1, 0), (1, 1)):
        y2, x2 = ys + dy, xs + dx
        ok = (y2 >= 0) & (y2 < mask.shape[0]) & (x2 >= 0) & (x2 < mask.shape[1])
        j = np.where(
            ok,
            idx[np.clip(y2, 0, mask.shape[0] - 1), np.clip(x2, 0, mask.shape[1] - 1)],
            -1,
        )
        keep = j >= 0
        rows.append(np.nonzero(keep)[0])
        cols.append(j[keep])
        wts.append(np.full(keep.sum(), float(np.hypot(dy, dx))))
    r, c, w = np.concatenate(rows), np.concatenate(cols), np.concatenate(wts)
    G = coo_matrix(
        (np.concatenate([w, w]), (np.concatenate([r, c]), np.concatenate([c, r]))),
        shape=(n, n),
    ).tocsr()
    d0 = dijkstra(G, indices=0)
    d0[~np.isfinite(d0)] = -1
    a = int(np.argmax(d0))
    da, pred = dijkstra(G, indices=a, return_predecessors=True)
    da[~np.isfinite(da)] = -1
    b = int(np.argmax(da))
    path = [b]
    while path[-1] != a:
        path.append(int(pred[path[-1]]))
    P = np.column_stack([xs[path], ys[path]]).astype(np.float64)
    if len(P) >= 5:  # smooth away pixel steps
        k = np.ones(5) / 5
        P[2:-2] = np.column_stack(
            [np.convolve(P[:, 0], k, "valid"), np.convolve(P[:, 1], k, "valid")]
        )
    return P


def _angles(P, w):
    i = np.arange(w, len(P) - w)
    v1, v2 = P[i] - P[i - w], P[i + w] - P[i]
    cosang = (v1 * v2).sum(1) / (
        np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9
    )
    return i, np.degrees(np.arccos(np.clip(cosang, -1, 1)))


def find_turns(P):
    """Sharp turns of the main axis that persist over 3 cm either side and sit away from the ends.

    The long baseline ignores the axis wandering inside a leaf; the end margin ignores the axis
    running out into a leaf, a root or a hooked tip.
    """
    n = len(P)
    margin = int(max(4 * RES, 0.15 * n))
    if n < 2 * max(W2, margin) + 1:
        return []
    i, ang = _angles(P, W2)
    ok = (i >= margin) & (i < n - margin)
    turns = []
    for k in np.argsort(-ang):
        if ang[k] < TURN:
            break
        if ok[k] and all(abs(int(i[k]) - t) > W2 for t in turns):
            turns.append(int(i[k]))
    # pin each turn to the sharpest point nearby
    i1, a1 = _angles(P, W)
    out = []
    for t in turns:
        near = (i1 >= t - W2 // 2) & (i1 <= t + W2 // 2)
        out.append(int(i1[near][np.argmax(a1[near])]) if near.any() else t)
    return sorted(out)


def _unit(v):
    return v / (np.linalg.norm(v) + 1e-9)


def unfold(mask, variant, active=True, path_mask=None):
    """Returns (result mask, number of turns undone). `active=False` finds nothing (still-folded control)."""
    P = main_axis(mask if path_mask is None else path_mask)
    turns = find_turns(P) if active else []
    if not turns:
        return mask, 0
    T = [np.eye(3)]
    for t in turns:
        p = P[t]
        d1, d2 = (
            _unit(P[t] - P[max(0, t - W2)]),
            _unit(P[min(len(P) - 1, t + W2)] - P[t]),
        )
        if variant == "R":
            phi = np.arctan2(d1[1], d1[0]) - np.arctan2(d2[1], d2[0])
            A = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
        else:
            c = d1 + d2
            c = _unit(c) if np.linalg.norm(c) > 1e-3 else np.array([-d1[1], d1[0]])
            A = 2 * np.outer(c, c) - np.eye(2)
        L = np.eye(3)
        L[:2, :2] = A
        L[:2, 2] = p - A @ p
        T.append(T[-1] @ L)
    ys, xs = np.nonzero(mask)
    _, near = cKDTree(P).query(np.column_stack([xs, ys]))
    seg = np.searchsorted(np.array(turns), near, side="right")
    # stand the unfolded axis upright
    Q = np.vstack(
        [
            (
                T[np.searchsorted(turns, i, side="right")]
                @ np.array([P[i, 0], P[i, 1], 1.0])
            )[:2]
            for i in range(0, len(P), 5)
        ]
    )
    u = np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2][0]
    rot = np.pi / 2 - np.arctan2(u[1], u[0])
    Gm = np.eye(3)
    Gm[:2, :2] = [[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]]
    T = [Gm @ t for t in T]
    pts = np.column_stack([xs, ys, np.ones(len(xs))])
    moved = np.vstack(
        [(T[k] @ pts[seg == k].T).T[:, :2] for k in range(len(T)) if (seg == k).any()]
    )
    lo = np.floor(moved.min(0)) - 4
    size = (np.ceil(moved.max(0)) - lo + 5).astype(int)
    out = np.zeros((size[1], size[0]), bool)
    for k in range(len(T)):
        if not (seg == k).any():
            continue
        part = np.zeros(mask.shape, np.float32)
        part[ys[seg == k], xs[seg == k]] = 1
        M = T[k][:2].copy()
        M[:, 2] -= lo
        out |= (
            cv2.warpAffine(
                part, M, (int(size[0]), int(size[1])), flags=cv2.INTER_LINEAR
            )
            > 0.4
        )
    out = cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(2)) > 0
    return out, len(turns)


def virtual_sheet(M, variant, active=True):
    """The cutout with every sharply turned piece replaced by its unfolded form, set to the right."""
    M = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(2)) > 0
    # group pieces separated by hairline breaks (up to about 4 mm) so the axis can cross them
    grouped = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(6)) > 0
    lab, n = ndi.label(grouped, EIGHT)
    keep = M.copy()
    extra, turns = [], 0
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if np.hypot(h, w) < MIN_LEN:
            continue
        group = lab[sl] == i
        piece = group & M[sl]
        res, k = unfold(piece, variant, active, path_mask=group)
        if k:
            keep[sl][piece] = False
            extra.append(res)
            turns += k
    gap = int(2 * RES)
    H = max([keep.shape[0]] + [e.shape[0] for e in extra])
    Wd = keep.shape[1] + sum(e.shape[1] + gap for e in extra)
    V = np.zeros((H, Wd), bool)
    V[: keep.shape[0], : keep.shape[1]] = keep
    x = keep.shape[1] + gap
    for e in extra:
        V[: e.shape[0], x : x + e.shape[1]] = e
        x += e.shape[1] + gap
    return V, turns


# ---------- controls ----------
def flip_fold(S):
    """Lower 40% flipped over a crease through the break, tilted 20 degrees: a pressed V-fold."""
    h, w = S.shape
    cut = int(0.6 * h)
    xs = np.nonzero(S[cut])[0]
    if len(xs) == 0:
        raise SystemExit("flip-fold control: no stem at the cut row")
    p = np.array([float(xs.mean()), float(cut)])
    pad = h
    upper = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    lower = upper.copy()
    upper[pad : pad + cut, pad : pad + w] = S[:cut]
    lower[pad + cut : pad + h, pad : pad + w] = S[cut:]
    c = np.array([np.cos(np.radians(20)), np.sin(np.radians(20))])
    A = 2 * np.outer(c, c) - np.eye(2)
    pp = p + pad
    Mx = np.column_stack([A, pp - A @ pp])
    lower = cv2.warpAffine(
        lower, Mx, (upper.shape[1], upper.shape[0]), flags=cv2.INTER_LINEAR
    )
    out = (upper > 0.5) | (lower > 0.4)
    ys, xs = np.nonzero(out)
    return out[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]


def on_canvas(S):
    side = int(max(S.shape) + 6 * RES)
    c = np.zeros((side, side), bool)
    y0, x0 = (side - S.shape[0]) // 2, (side - S.shape[1]) // 2
    c[y0 : y0 + S.shape[0], x0 : x0 + S.shape[1]] = S
    return c


def _control_job(args):
    name, S, kind, variant, active = args
    src = dict(swing=d.folded, flip=flip_fold, straight=lambda s: s)[kind](S)
    V, k = virtual_sheet(on_canvas(src), variant, active)
    r = d.register(S, V)
    r.update(name=name, kind=kind, variant=variant, active=active, turns=k)
    return r


def control_picks():
    sils = [(os.path.basename(p)[8:-4],) + d.load_sil(p) for p, _ in d.pairs()]
    ok35 = [t for t in sils if t[2] <= 35]
    small = min(ok35, key=lambda t: t[2])
    rest = [t for t in ok35 if t[0] != small[0]]
    thin = min(rest, key=lambda t: t[1].sum() / t[1].shape[0])
    leafy = max(rest, key=lambda t: t[1].sum() / t[1].shape[0])
    return [small, thin, leafy]


def cmd_controls():
    jobs = []
    for name, S, _, _ in control_picks():
        jobs += [
            (name, S, "swing", "R", True),
            (name, S, "flip", "M", True),
            (name, S, "straight", "R", True),
            (name, S, "straight", "M", True),
            (name, S, "swing", "R", False),
            (name, S, "flip", "M", False),
        ]
    with Pool(min(8, len(jobs))) as pool:
        res = pool.map(_control_job, jobs)
    lines, fail, n = [], [], {}
    for r in res:
        tag = f"{r['kind']}/{r['variant']}/{'on' if r['active'] else 'off'}"
        n[tag] = n.get(tag, 0) + 1
        lines.append(
            f"{tag:16s} {r['name']:14s} F1={r['f1']:.3f} rec={r['recall']:.3f} prec={r['precision']:.3f} turns={r['turns']}"
        )
        if r["active"] and r["kind"] in ("swing", "flip") and r["f1"] < 0.90:
            fail.append(
                f"control {1 if r['kind'] == 'swing' else 2} failed for {r['name']}: {r['f1']:.3f}"
            )
        if r["active"] and r["kind"] == "straight" and r["f1"] < 0.95:
            fail.append(
                f"control 3 failed for {r['name']} ({r['variant']}): {r['f1']:.3f}"
            )
        if not r["active"] and r["f1"] >= 0.85:
            fail.append(
                f"control 4 failed for {r['name']} ({r['kind']}): still-folded plant scores {r['f1']:.3f}"
            )
    if sorted(n.values()) != [3] * 6:
        fail.append(f"controls ran the wrong number of cases: {n}")
    verdict = "PASS" if not fail else "FAIL"
    with open(os.path.join(HERE, "out", "controls.txt"), "w") as fh:
        fh.write("\n".join(lines + fail + [verdict]) + "\n")
    print("\n".join(lines + fail + [verdict]))
    if fail:
        sys.exit(1)


# ---------- real ----------
def _build_job(args):
    key, variant = args
    V, k = virtual_sheet(d.load_cut("A", key), variant)
    os.makedirs(os.path.join(HERE, "out", f"virtual_{variant}"), exist_ok=True)
    Image.fromarray((V * 255).astype(np.uint8)).save(
        os.path.join(HERE, "out", f"virtual_{variant}", key + ".png")
    )
    return key, variant, k, V.shape


def cmd_build():
    keys = sorted({d.ref_key(r) for _, r in d.pairs()})
    with Pool(8) as pool:
        for key, variant, k, shape in pool.map(
            _build_job, [(k, v) for k in keys for v in "RM"]
        ):
            print(f"{key:18s} {variant} turns undone {k:2d} canvas {shape}", flush=True)


def _score_job(args):
    name, spath, key, variant = args
    S, hcm, _ = d.load_sil(spath)
    V = (
        np.array(
            Image.open(os.path.join(HERE, "out", f"virtual_{variant}", key + ".png"))
        )
        > 127
    )
    r = d.register(S, V)
    r.update(name=name, sheet=key, variant=variant, height_cm=round(hcm, 1))
    return r


def cmd_score():
    ctl = os.path.join(HERE, "out", "controls.txt")
    if not os.path.exists(ctl) or open(ctl).read().strip().splitlines()[-1] != "PASS":
        raise SystemExit("score: controls have not passed; run `controls` first")
    only = sys.argv[2:]  # optional plant names: score only these
    jobs = []
    for spath, ref in d.pairs():
        name = os.path.basename(spath)[8:-4]
        if only and name not in only:
            continue
        for v in "RM":
            jobs.append((name, spath, d.ref_key(ref), v))
    with Pool(8) as pool:
        res = pool.map(_score_job, jobs, chunksize=1)
    cols = [
        "name",
        "sheet",
        "variant",
        "height_cm",
        "f1",
        "recall",
        "precision",
        "theta",
        "scale",
        "top",
        "left",
    ]
    fn = "scores_pilot.csv" if only else "scores.csv"
    with open(os.path.join(HERE, "out", fn), "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(res)
    print(fn, len(res), "rows")
    if not only and len(res) != 78:
        raise SystemExit("score: wrong number of rows")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "controls":
        cmd_controls()
    elif cmd == "build":
        cmd_build()
    elif cmd == "score":
        cmd_score()
    else:
        raise SystemExit(__doc__)
