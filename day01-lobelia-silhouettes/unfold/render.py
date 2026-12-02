"""Render an unfold (`prep` fixes folds and parts, `render` rotates the parts) and score it two ways:
strict = the code's own fold angles; angle-free = each angle re-tuned within +-30 degrees to the hand.
Inputs: the hand silhouettes (controls are made from them).
Outputs: out/controls_round4.txt; exits 1 naming the failed control.
Usage: python render.py controls"""

import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import membership

folds, skeleton, d = membership.folds, membership.skeleton, membership.d
RES, W2, SKIP = membership.RES, membership.W2, membership.SKIP


def prep(M, base, tip, active=True, shift=0):
    """Everything about the unfold except the final angles. shift moves each fold point (misplaced-fold control)."""
    P = folds.axis_between(M, base, tip)
    plant = membership.plant_of(M, P)
    turns = folds.turns_on(P) if active else []
    n = len(P)
    turns = [int(min(max(t + shift, W2), n - W2 - 1)) for t in turns]
    phis = []
    for t in turns:
        d1 = skeleton._unit(P[max(0, t - SKIP)] - P[max(0, t - SKIP - W2)])
        d2 = skeleton._unit(P[min(n - 1, t + SKIP + W2)] - P[min(n - 1, t + SKIP)])
        phis.append(float(np.arctan2(d1[1], d1[0]) - np.arctan2(d2[1], d2[0])))
    if turns:
        ys, xs, seg, overlap = membership.assign(plant, P, turns)
    else:
        ys, xs = np.nonzero(plant)
        seg, overlap = np.zeros(len(ys), int), False
    return dict(
        P=P,
        turns=turns,
        phis=phis,
        ys=ys,
        xs=xs,
        seg=seg,
        overlap=overlap,
        shape=M.shape,
    )


def render(pp, dphi=None):
    ys, xs, seg, P = pp["ys"], pp["xs"], pp["seg"], pp["P"]
    T = [np.eye(3)]
    for j, t in enumerate(pp["turns"]):
        phi = pp["phis"][j] + (np.radians(dphi[j]) if dphi is not None else 0.0)
        A = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
        L = np.eye(3)
        L[:2, :2] = A
        L[:2, 2] = P[t] - A @ P[t]
        T.append(T[-1] @ L)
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
        part = np.zeros(pp["shape"], np.float32)
        part[ys[seg == k], xs[seg == k]] = 1
        Mx = T[k][:2].copy()
        Mx[:, 2] -= lo
        out |= (
            cv2.warpAffine(
                part, Mx, (int(size[0]), int(size[1])), flags=cv2.INTER_LINEAR
            )
            > 0.4
        )
    out = cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, d._disk(2)) > 0
    return np.pad(out, int(2 * RES))


def _reg(args):
    S, pp, dphi = args
    r = d.register(S, render(pp, dphi))
    return r["f1"], dphi, r


def score_both(S, pp, pool):
    """(strict result, angle-free result, degrees each fold's angle moved)."""
    k = len(pp["turns"])
    strict = d.register(S, render(pp))
    if k == 0:
        return strict, strict, []
    best_f, best_d, best_r = strict["f1"], [0.0] * k, strict
    for j in range(k):
        for grid in (range(-30, 31, 5), range(-4, 5, 1)):
            cands = []
            for x in grid:
                dd = list(best_d)
                dd[j] = best_d[j] + x
                if abs(dd[j]) <= 30 and x != 0:
                    cands.append(dd)
            for f, dd, r in pool.map(_reg, [(S, pp, c) for c in cands]):
                if f > best_f:
                    best_f, best_d, best_r = f, dd, r
    return strict, best_r, best_d


def clean_fold(S):
    """A clean planted fold, built on the gap-bridged plant so fragments fold too."""
    h, w = S.shape
    rows = np.arange(int(0.5 * h), int(0.7 * h))
    widths = np.array([S[r].sum() if S[r].sum() > 0 else 10**6 for r in rows])
    cut = int(rows[np.argmin(widths)])
    p = np.array([float(np.nonzero(S[cut])[0].mean()), float(cut)])
    tip = np.array([float(np.nonzero(S[0])[0].mean()), 0.0])
    base = np.array([float(np.nonzero(S[h - 1])[0].mean()), float(h - 1)])
    bridged = cv2.morphologyEx(
        np.pad(S, 8).astype(np.uint8), cv2.MORPH_CLOSE, d._disk(6)
    )[8:-8, 8:-8]
    cutm = bridged.copy()
    cv2.circle(cutm, (int(round(p[0])), cut), int(S[cut].sum() / 2 + 8), 0, -1)
    lab, _ = ndi.label(cutm > 0, np.ones((3, 3), bool))
    lb = lab[h - 1, int(round(base[0]))]
    lt = lab[0, int(round(tip[0]))]
    whole = bool(lb) and lt != lb
    below = np.arange(h)[:, None] >= cut
    if (
        whole
    ):  # every piece centered below the cut folds, not only the one touching the base
        ids = [
            i
            for i in range(1, lab.max() + 1)
            if i != lt and ndi.center_of_mass(lab == i)[0] >= cut
        ]
        lower = (S & np.isin(lab, ids)) | (S & (lab == 0) & below)
    else:
        lower = S & below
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
    frac = float(lower.sum()) / max(1, int(S.sum()))
    return (
        (U > 0.5) | sw,
        tip + pad,
        A3 @ np.array([base[0] + pad, base[1] + pad, 1.0]),
        ang,
        ov,
        whole,
        frac,
    )


def cmd_controls():
    lines, fail, n = [], [], 0
    with Pool(8) as pool:
        for name, S, _, _ in skeleton.control_picks():
            M, tip, base, ang, ov, whole, frac = clean_fold(S)
            info = f"swing {ang:+d}, {frac:.0%} of the plant folded, overlap_px {ov}, leaves_whole {whole}"
            if not 0.15 <= frac <= 0.6:
                fail.append(
                    f"planted fold for {name} moved {frac:.0%} of the plant: not a real fold"
                )
            strict, free, dd = score_both(S, prep(M, base, tip), pool)
            n += 1
            lines.append(
                f"clean     {name:12s} strict {strict['f1']:.3f}  angle-free {free['f1']:.3f}  angle moved {dd}  [{info}]"
            )
            if free["f1"] < 0.90:
                fail.append(f"control 1 failed for {name}: angle-free {free['f1']:.3f}")
            off = d.register(S, render(prep(M, base, tip, active=False)))
            n += 1
            lines.append(f"off       {name:12s} strict {off['f1']:.3f}")
            if off["f1"] >= 0.85:
                fail.append(
                    f"control 3 failed for {name}: still-folded plant scores {off['f1']:.3f}"
                )
            Ms, tips, bases = folds.planted(S, "straight")
            st = d.register(S, render(prep(Ms, bases, tips)))
            n += 1
            lines.append(f"straight  {name:12s} strict {st['f1']:.3f}")
            if st["f1"] < 0.95:
                fail.append(f"control 2 failed for {name}: {st['f1']:.3f}")
            _, wrong, dw = score_both(S, prep(M, base, tip, shift=int(3 * RES)), pool)
            n += 1
            lines.append(
                f"misplaced {name:12s} angle-free {wrong['f1']:.3f}  angle moved {dw}"
            )
            if wrong["f1"] >= 0.90:
                fail.append(
                    f"control 4 failed for {name}: fold 3 cm off still scores {wrong['f1']:.3f} angle-free"
                )
    if n != 12:
        fail.append(f"controls ran {n} cases, expected 12")
    verdict = "PASS" if not fail else "FAIL"
    with open(os.path.join(HERE, "out", "controls_round4.txt"), "w") as fh:
        fh.write("\n".join(lines + fail + [verdict]) + "\n")
    print("\n".join(lines + fail + [verdict]))
    if fail:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "controls":
        cmd_controls()
    else:
        raise SystemExit(__doc__)
