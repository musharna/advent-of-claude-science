"""Leave chosen zones out of scoring: hand-only zones are mapped back to the hand silhouette's own
frame, code-only zones are cut from the code's result; prints the strict score before and after.
Inputs: as zones.py; the pipeline runs with detached leaves left off (variant drop).
Outputs: out/excluded_<NAME>.png (white = not scored), tmp/excluded_check_<NAME>.png under $CLAUDE_JOB_DIR or here.
Usage: python exclude_zones.py NAME KEY BASEX,BASEY TIPX,TIPY [ZONE,ZONE...] (no zones: list them)"""

import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zones

unfold = zones.unfold
d, RES = unfold.d, unfold.RES


def center_crop(a, shape):
    y, x = (a.shape[0] - shape[0]) // 2, (a.shape[1] - shape[1]) // 2
    out = np.zeros(shape, a.dtype)
    ys, xs = max(0, y), max(0, x)
    part = a[ys : ys + shape[0], xs : xs + shape[1]]
    oy, ox = max(0, -y), max(0, -x)
    out[oy : oy + part.shape[0], ox : ox + part.shape[1]] = part
    return out


def to_hand_frame(mask, C):
    """Upright zone frame -> the hand silhouette's own pixel frame (undoes d.warp twice and the placement)."""
    r, S = C["r"], C["S"]
    # zone frame -> code frame
    back = center_crop(d.warp(mask.astype(np.float32), r["theta"], 1.0), C["shape0"])
    T = d.warp(S.astype(np.float32), r["theta"], r["scale"])
    t, l = int(r["top"]), int(r["left"])
    win = np.zeros(T.shape, np.float32)
    y0, x0, y1, x1 = (
        max(0, t),
        max(0, l),
        min(back.shape[0], t + T.shape[0]),
        min(back.shape[1], l + T.shape[1]),
    )
    win[y0 - t : y1 - t, x0 - l : x1 - l] = back[y0:y1, x0:x1]
    return center_crop(d.warp(win, -r["theta"], 1.0 / r["scale"]), S.shape) > 0.5


def main():
    name, key = sys.argv[1], sys.argv[2]
    b, t = [[float(v) for v in a.split(",")] for a in sys.argv[3:5]]
    C = zones.compute(name, key, b, t, variant="drop")
    for i, z in enumerate(C["zones"], 1):
        print(i, z["who"], z["cm2"], "cm2")
    if len(sys.argv) < 6:
        return
    picked = [C["zones"][int(v) - 1] for v in sys.argv[5].split(",")]
    hand = [q for q in picked if q["who"] == "hand only"]
    code = [q for q in picked if q["who"] == "code only"]
    z = dict(
        cm2=round(sum(q["cm2"] for q in hand), 2),
        mask=np.any([q["mask"] for q in hand], axis=0),
    )
    S = C["S"]
    ex = to_hand_frame(z["mask"], C) & S
    if (
        code
    ):  # a code-only zone is taken out of the code's result, not the hand silhouette
        cm = np.any([q["mask"] for q in code], axis=0)
        back = (
            center_crop(
                d.warp(cm.astype(np.float32), C["r"]["theta"], 1.0), C["shape0"]
            )
            > 0.5
        )
        back = cv2.dilate(back.astype(np.uint8), d._disk(2)) > 0
        print(f"code-only zones not scored: {sum(q['cm2'] for q in code):.2f} cm2")
        C["U0"] = C["U0"] & ~back
    ex = cv2.dilate(ex.astype(np.uint8), d._disk(2)) > 0  # resampling loses a rim
    cv2.imwrite(
        os.path.join(HERE, "out", f"excluded_{name}.png"),
        (ex & S).astype(np.uint8) * 255,
    )
    before = d.register(S, unfold.render.render(C["pp"]))
    after = d.register(S & ~ex, C["U0"])
    print(
        f"{name}: zone {sys.argv[5]} = {z['cm2']} cm2 in the audit frame, {(ex & S).sum() / RES**2:.2f} cm2 taken out of the hand silhouette ({S.sum() / RES**2:.1f} cm2)"
    )
    print(
        f"strict score, detached leaf left off: {before['f1']:.3f} against the hand silhouette as drawn; {after['f1']:.3f} with that leaf not scored"
    )
    img = np.full(S.shape + (3,), 251, np.uint8)
    img[S] = (120, 120, 120)
    img[ex & S] = (40, 90, 200)
    cv2.imwrite(
        os.path.join(
            os.environ.get("CLAUDE_JOB_DIR", HERE), "tmp", f"excluded_check_{name}.png"
        ),
        img[..., ::-1],
    )


if __name__ == "__main__":
    main()
