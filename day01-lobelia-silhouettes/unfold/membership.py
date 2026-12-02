"""Part membership: cut the plant at each fold so every leaf stays whole with the part it is attached
to, then rotate each part so the stem keeps its direction from before the fold (base and tip given).
Inputs: the hand silhouettes (controls are made from them). `unfold2` returns (mask, folds, overlap).
Outputs: out/controls_round2.txt; exits 1 naming the failed control.
Usage: python membership.py controls"""

import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import folds

skeleton, d = folds.skeleton, folds.d
RES, W, W2 = skeleton.RES, skeleton.W, skeleton.W2
SKIP = int(0.5 * RES)  # leave 5 mm either side of a turn out of the direction estimate
EIGHT = np.ones((3, 3), bool)


def plant_of(M, P):
    grouped = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(6)) > 0
    lab, _ = ndi.label(grouped, EIGHT)
    ids = np.unique(lab[P[:, 1].round().astype(int), P[:, 0].round().astype(int)])
    return np.isin(lab, ids[ids > 0]) & M


def assign(plant, P, turns):
    """Segment number for every plant pixel: whole attached pieces, not nearest-stem slices."""
    ys, xs = np.nonzero(plant)
    dist, near = cKDTree(P).query(np.column_stack([xs, ys]))
    tarr = np.array(turns)
    seg = np.searchsorted(tarr, near, side="right")
    dt = cv2.distanceTransform(plant.astype(np.uint8), cv2.DIST_L2, 5)
    cutm = plant.astype(np.uint8)
    for t in turns:
        px, py = int(round(P[t, 0])), int(round(P[t, 1]))
        cv2.circle(cutm, (px, py), int(1.5 * dt[py, px] + 3), 0, -1)
    lab, n = ndi.label(cutm > 0, EIGHT)
    pr = P.round().astype(int)
    plab = lab[pr[:, 1], pr[:, 0]]
    pseg = np.searchsorted(tarr, np.arange(len(P)), side="right")
    pix = lab[ys, xs]
    overlap = False
    for c in range(1, n + 1):
        inpix = pix == c
        segs = np.unique(pseg[plab == c])
        if len(segs) == 1:
            seg[inpix] = segs[0]
        elif len(segs) > 1:
            overlap = (
                True  # the parts are still joined after the cut: one lies on the other
            )
        else:
            seg[inpix] = seg[inpix][np.argmin(dist[inpix])]
    return ys, xs, seg, overlap


def unfold2(M, base, tip, active=True):
    P = folds.axis_between(M, base, tip)
    plant = plant_of(M, P)
    turns = folds.turns_on(P) if active else []
    ys, xs = np.nonzero(plant)
    if not turns:
        return plant[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1], 0, False
    n = len(P)
    T = [np.eye(3)]
    for t in turns:
        p = P[t]
        d1 = skeleton._unit(P[max(0, t - SKIP)] - P[max(0, t - SKIP - W2)])
        d2 = skeleton._unit(P[min(n - 1, t + SKIP + W2)] - P[min(n - 1, t + SKIP)])
        phi = np.arctan2(d1[1], d1[0]) - np.arctan2(d2[1], d2[0])
        A = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
        L = np.eye(3)
        L[:2, :2] = A
        L[:2, 2] = p - A @ p
        T.append(T[-1] @ L)
    ys, xs, seg, overlap = assign(plant, P, turns)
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
    return (
        cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(2)) > 0,
        len(turns),
        overlap,
    )


def clean_fold(S):
    """A clean planted fold: cut on bare stem, leaves whole, parts not overlapping."""
    h, w = S.shape
    rows = np.arange(int(0.5 * h), int(0.7 * h))
    widths = np.array([S[r].sum() if S[r].sum() > 0 else 10**6 for r in rows])
    cut = int(rows[np.argmin(widths)])
    p = np.array([float(np.nonzero(S[cut])[0].mean()), float(cut)])
    tip = np.array([float(np.nonzero(S[0])[0].mean()), 0.0])
    base = np.array([float(np.nonzero(S[h - 1])[0].mean()), float(h - 1)])
    cutm = S.astype(np.uint8)
    cv2.circle(cutm, (int(round(p[0])), cut), int(S[cut].sum() / 2 + 3), 0, -1)
    lab, _ = ndi.label(cutm > 0, EIGHT)
    lb = lab[h - 1, int(round(base[0]))]
    whole = bool(lb) and lab[0, int(round(tip[0]))] != lb
    if whole:
        lower = lab == lb
        lower |= S & (cutm == 0) & (np.arange(h)[:, None] >= cut)
    else:
        lower = S & (np.arange(h)[:, None] >= cut)
    upper = S & ~lower
    pad = h
    U = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    Lo = U.copy()
    U[pad : pad + h, pad : pad + w] = upper
    Lo[pad : pad + h, pad : pad + w] = lower
    near = np.zeros(U.shape, np.uint8)
    cv2.circle(near, (int(pad + p[0]), int(pad + p[1])), int(RES), 1, -1)
    best = None
    for ang in (140, -140, 120, -120, 100, -100):
        A3 = cv2.getRotationMatrix2D((pad + p[0], pad + p[1]), ang, 1.0)
        sw = (
            cv2.warpAffine(Lo, A3, (U.shape[1], U.shape[0]), flags=cv2.INTER_LINEAR)
            > 0.4
        )
        ov = int(((U > 0.5) & sw & (near == 0)).sum())
        if best is None or ov < best[0]:
            best = (ov, ang, sw, A3)
        if ov == 0:
            break
    ov, ang, sw, A3 = best
    return (
        (U > 0.5) | sw,
        tip + pad,
        A3 @ np.array([base[0] + pad, base[1] + pad, 1.0]),
        ang,
        ov,
        whole,
    )


def cmd_controls():
    lines, fail, n = [], [], 0
    for name, S, _, _ in skeleton.control_picks():
        M, tip, base, ang, ov, whole = clean_fold(S)
        info = f"swing {ang:+d} overlap_px {ov} leaves_whole {whole}"
        if ov != 0:
            fail.append(f"control 1 could not make a clean fold for {name} ({info})")
        for kind, active in (("clean", True), ("clean", False)):
            U, k, over = unfold2(M, base, tip, active)
            r = d.register(S, np.pad(U, int(2 * RES)))
            n += 1
            lines.append(
                f"{kind}/{'on' if active else 'off':3s} {name:12s} F1={r['f1']:.3f} rec={r['recall']:.3f} prec={r['precision']:.3f} turns={k} joined={over} [{info}]"
            )
            if active and r["f1"] < 0.90:
                fail.append(f"control 1 failed for {name}: {r['f1']:.3f}")
            if not active and r["f1"] >= 0.85:
                fail.append(
                    f"control 3 failed for {name}: still-folded plant scores {r['f1']:.3f}"
                )
        Ms, tips, bases = folds.planted(S, "straight")
        U, k, over = unfold2(Ms, bases, tips)
        r = d.register(S, np.pad(U, int(2 * RES)))
        n += 1
        lines.append(f"straight  {name:12s} F1={r['f1']:.3f} turns={k}")
        if r["f1"] < 0.95:
            fail.append(f"control 2 failed for {name}: {r['f1']:.3f}")
        # a fold whose swung part lies on the rest of the plant: reported, not gating
        Mh, tiph, baseh = folds.planted(S, "swing")
        U, k, over = unfold2(Mh, baseh, tiph)
        r = d.register(S, np.pad(U, int(2 * RES)))
        lines.append(
            f"occluded  {name:12s} F1={r['f1']:.3f} turns={k} joined={over} (not gating)"
        )
    if n != 9:
        fail.append(f"controls ran {n} gating cases, expected 9")
    verdict = "PASS" if not fail else "FAIL"
    with open(os.path.join(HERE, "out", "controls_round2.txt"), "w") as fh:
        fh.write("\n".join(lines + fail + [verdict]) + "\n")
    print("\n".join(lines + fail + [verdict]))
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "controls":
        cmd_controls()
    else:
        raise SystemExit(__doc__)
