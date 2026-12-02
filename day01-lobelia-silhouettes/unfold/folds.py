"""Folds on a stem axis routed between given base and tip: sharp turns persisting over 3 cm, each
undone by swinging (R) or flipping (M) the far part; also builds planted-fold control canvases.
Inputs: the hand silhouettes (controls are made from them).
Outputs: out/controls_guided.txt; exits 1 naming the failed control.
Usage: python folds.py controls"""

import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skeleton

d = skeleton.d
RES, W, W2, TURN = skeleton.RES, skeleton.W, skeleton.W2, skeleton.TURN


def axis_between(mask, a, b):
    """Cheapest route from a to b (x, y): along the middle of the plant, jumping small breaks."""
    dt = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
    cost = np.where(mask, 1.0 + 4.0 / np.maximum(dt, 1.0), 40.0)
    path, _ = route_through_array(
        cost,
        (int(round(a[1])), int(round(a[0]))),
        (int(round(b[1])), int(round(b[0]))),
        fully_connected=True,
        geometric=True,
    )
    P = np.array(path, float)[:, ::-1]
    if len(P) >= 9:
        k = np.ones(9) / 9
        P[4:-4] = np.column_stack(
            [np.convolve(P[:, 0], k, "valid"), np.convolve(P[:, 1], k, "valid")]
        )
    return P


def turns_on(P):
    if len(P) < 2 * W2 + 1:
        return []
    i, ang = skeleton._angles(P, W2)
    turns = []
    for k in np.argsort(-ang):
        if ang[k] < TURN:
            break
        if all(abs(int(i[k]) - t) > W2 for t in turns):
            turns.append(int(i[k]))
    i1, a1 = skeleton._angles(P, W)
    out = []
    for t in turns:
        near = (i1 >= t - W2 // 2) & (i1 <= t + W2 // 2)
        out.append(int(i1[near][np.argmax(a1[near])]) if near.any() else t)
    return sorted(out)


def unfold_guided(M, a, b, variant, active=True):
    """M: whole canvas mask. Returns (unfolded plant alone, turns)."""
    P = axis_between(M, a, b)
    turns = turns_on(P) if active else []
    # the plant = every piece (after bridging hairline breaks) that the axis runs through
    grouped = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(6)) > 0
    lab, _ = ndi.label(grouped, skeleton.EIGHT)
    ids = np.unique(lab[P[:, 1].round().astype(int), P[:, 0].round().astype(int)])
    plant = np.isin(lab, ids[ids > 0]) & M
    ys, xs = np.nonzero(plant)
    if not turns:
        return plant[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1], 0
    T = [np.eye(3)]
    for t in turns:
        p = P[t]
        d1, d2 = (
            skeleton._unit(P[t] - P[max(0, t - W2)]),
            skeleton._unit(P[min(len(P) - 1, t + W2)] - P[t]),
        )
        if variant == "R":
            phi = np.arctan2(d1[1], d1[0]) - np.arctan2(d2[1], d2[0])
            A = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
        else:
            c = d1 + d2
            c = (
                skeleton._unit(c)
                if np.linalg.norm(c) > 1e-3
                else np.array([-d1[1], d1[0]])
            )
            A = 2 * np.outer(c, c) - np.eye(2)
        L = np.eye(3)
        L[:2, :2] = A
        L[:2, 2] = p - A @ p
        T.append(T[-1] @ L)
    _, near = cKDTree(P).query(np.column_stack([xs, ys]))
    seg = np.searchsorted(np.array(turns), near, side="right")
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
        part = np.zeros(M.shape, np.float32)
        part[ys[seg == k], xs[seg == k]] = 1
        Mx = T[k][:2].copy()
        Mx[:, 2] -= lo
        out |= (
            cv2.warpAffine(
                part, Mx, (int(size[0]), int(size[1])), flags=cv2.INTER_LINEAR
            )
            > 0.4
        )
    return cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(2)) > 0, len(
        turns
    )


def planted(S, kind):
    """Canvas with the plant folded at 60% of its height, plus where its tip and base ended up."""
    h, w = S.shape
    cut = int(0.6 * h)
    xs = np.nonzero(S[cut])[0]
    p = np.array([float(xs.mean()), float(cut)])
    tip = np.array([float(np.nonzero(S[0])[0].mean()), 0.0])
    base = np.array([float(np.nonzero(S[h - 1])[0].mean()), float(h - 1)])
    pad = h
    upper = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    lower = upper.copy()
    upper[pad : pad + cut, pad : pad + w] = S[:cut]
    lower[pad + cut : pad + h, pad : pad + w] = S[cut:]
    if kind == "straight":
        return (upper + lower) > 0.5, tip + pad, base + pad
    if kind == "swing":
        A3 = cv2.getRotationMatrix2D((pad + p[0], pad + p[1]), 140, 1.0)
    else:
        c = np.array([np.cos(np.radians(20)), np.sin(np.radians(20))])
        A = 2 * np.outer(c, c) - np.eye(2)
        pp = p + pad
        A3 = np.column_stack([A, pp - A @ pp])
    lower = cv2.warpAffine(
        lower, A3, (upper.shape[1], upper.shape[0]), flags=cv2.INTER_LINEAR
    )
    return (
        (upper > 0.5) | (lower > 0.4),
        tip + pad,
        A3 @ np.array([base[0] + pad, base[1] + pad, 1.0]),
    )


def cmd_controls():
    lines, fail, n = [], [], 0
    for name, S, _, _ in skeleton.control_picks():
        for kind, variant, active in (
            ("swing", "R", True),
            ("flip", "M", True),
            ("straight", "R", True),
            ("straight", "M", True),
            ("swing", "R", False),
            ("flip", "M", False),
        ):
            M, tip, base = planted(S, kind)
            U, k = unfold_guided(M, base, tip, variant, active)
            r = d.register(S, np.pad(U, int(2 * RES)))
            n += 1
            tag = f"{kind}/{variant}/{'on' if active else 'off'}"
            lines.append(
                f"{tag:16s} {name:14s} F1={r['f1']:.3f} rec={r['recall']:.3f} prec={r['precision']:.3f} turns={k}"
            )
            if active and kind in ("swing", "flip") and r["f1"] < 0.90:
                fail.append(
                    f"control {1 if kind == 'swing' else 2} failed for {name}: {r['f1']:.3f}"
                )
            if active and kind == "straight" and r["f1"] < 0.95:
                fail.append(f"control 3 failed for {name} ({variant}): {r['f1']:.3f}")
            if not active and r["f1"] >= 0.85:
                fail.append(
                    f"control 4 failed for {name} ({kind}): still-folded plant scores {r['f1']:.3f}"
                )
    if n != 18:
        fail.append(f"controls ran {n} cases, expected 18")
    verdict = "PASS" if not fail else "FAIL"
    with open(os.path.join(HERE, "out", "controls_guided.txt"), "w") as fh:
        fh.write("\n".join(lines + fail + [verdict]) + "\n")
    print("\n".join(lines + fail + [verdict]))
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "controls":
        cmd_controls()
    else:
        raise SystemExit(__doc__)
