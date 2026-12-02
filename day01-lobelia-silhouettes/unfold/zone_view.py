"""Chosen zones beside the sheet photo pixels; private, as it contains sheet photo pixels. Panels: the
sheet as mounted around the zone's source pixels | the photo unfolded by the code, hand outline in blue
| zone colors (gray both, orange code only, blue hand only). Env VARIANT=drop|attach (default drop).
Inputs: as zones.py plus out/sam3/sheets/<KEY>.jpg. Outputs: out/zone_<NAME>_<zones>_private.png.
Usage: python zone_view.py NAME KEY BASEX,BASEY TIPX,TIPY ZONE[,ZONE...]"""

import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zones

unfold = zones.unfold
d, RES = unfold.d, unfold.RES
K = 4 / 3  # photo pixels per cutout-frame pixel
Z = 4  # output pixels per frame pixel


def mats(pp, shape0, theta):
    """3x3 matrices, sheet frame -> upright zone frame, one per part (same steps as render.render + d.warp)."""
    P = pp["P"]
    T = [np.eye(3)]
    for j, t in enumerate(pp["turns"]):
        phi = pp["phis"][j]
        A = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
        Lm = np.eye(3)
        Lm[:2, :2] = A
        Lm[:2, 2] = P[t] - A @ P[t]
        T.append(T[-1] @ Lm)
    pts = np.column_stack([pp["xs"], pp["ys"], np.ones(len(pp["xs"]))])
    moved = np.vstack(
        [
            (T[k] @ pts[pp["seg"] == k].T).T[:, :2]
            for k in range(len(T))
            if (pp["seg"] == k).any()
        ]
    )
    lo = np.floor(moved.min(0)) - 4
    shift = np.eye(3)
    shift[:2, 2] = -lo + int(2 * RES)
    h, w = shape0
    M = cv2.getRotationMatrix2D((w / 2, h / 2), -theta, 1.0)
    c, si = abs(M[0, 0]), abs(M[0, 1])
    W, H = int(np.ceil(w * c + h * si)) + 2, int(np.ceil(w * si + h * c)) + 2
    M[0, 2] += W / 2 - w / 2
    M[1, 2] += H / 2 - h / 2
    R = np.vstack([M, [0, 0, 1]])
    return [R @ shift @ Tk for Tk in T]


def label(img, text):
    cv2.rectangle(img, (0, 0), (26 + 17 * len(text), 44), (255, 255, 255), -1)
    cv2.putText(
        img, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (20, 20, 20), 2, cv2.LINE_AA
    )


def main():
    name, key = sys.argv[1], sys.argv[2]
    b, t = [[float(v) for v in a.split(",")] for a in sys.argv[3:5]]
    want = [int(v) for v in sys.argv[5].split(",")]
    variant = os.environ.get("VARIANT", "drop")  # default: detached leaves left off
    C = zones.compute(name, key, b, t, variant=variant)
    U, H, found, pp = C["U"], C["H"], C["zones"], C["pp"]
    G = mats(pp, C["shape0"], C["theta"])
    photo = np.array(
        Image.open(os.path.join(HERE, "out", "sam3", "sheets", f"{key}.jpg")).convert(
            "RGB"
        )
    )
    sel = np.zeros(U.shape, bool)
    for i in want:
        sel |= found[i - 1]["mask"]
    ys, xs = np.nonzero(sel)
    code_zone = any(found[i - 1]["who"] == "code only" for i in want)
    near = (
        sel
        if code_zone
        else cv2.dilate(sel.astype(np.uint8), d._disk(int(0.6 * RES))) > 0
    )  # hand-only: the sheet pixels beside it
    m = int(2.5 * RES)
    y0, y1, x0, x1 = (
        max(0, ys.min() - m),
        min(U.shape[0], ys.max() + m),
        max(0, xs.min() - m),
        min(U.shape[1], xs.max() + m),
    )
    size = (int((x1 - x0) * Z), int((y1 - y0) * Z))
    view = np.array([[Z, 0, -x0 * Z], [0, Z, -y0 * Z], [0, 0, 1.0]])
    unK = np.diag([1 / K, 1 / K, 1.0])
    # panel 2: photo pixels moved as the code moved them
    canvas = np.full((size[1], size[0], 3), 250, np.uint8)
    seg = np.full(pp["shape"], -1, int)
    seg[pp["ys"], pp["xs"]] = pp["seg"]
    src_px = []  # sheet-frame pixels that end up inside the selected zones
    layers = [(seg == k, G[k], np.eye(3)) for k in range(len(G))]
    for (yy, xx), sh, k in pp["loose"]:
        body = np.zeros(pp["shape"], bool)
        body[yy, xx] = True
        Sh = np.eye(3)
        Sh[:2, 2] = sh
        landed = np.zeros(pp["shape"], bool)
        ok = (
            (yy + sh[1] >= 0)
            & (yy + sh[1] < pp["shape"][0])
            & (xx + sh[0] >= 0)
            & (xx + sh[0] < pp["shape"][1])
        )
        landed[yy[ok] + sh[1], xx[ok] + sh[0]] = True
        layers[k] = (
            layers[k][0] & ~landed,
            layers[k][1],
            layers[k][2],
        )  # the part without the piece slid onto it
        layers.append((body, G[k] @ Sh, np.eye(3)))
    for mask, Gk, _ in layers:
        if not mask.any():
            continue
        Mx = (view @ Gk)[:2]
        mk = (
            cv2.warpAffine(mask.astype(np.float32), Mx, size, flags=cv2.INTER_LINEAR)
            > 0.5
        )
        px = cv2.warpAffine(photo, (view @ Gk @ unK)[:2], size, flags=cv2.INTER_CUBIC)
        canvas[mk] = px[mk]
        yy, xx = np.nonzero(mask)
        q = (
            (Gk @ np.column_stack([xx, yy, np.ones(len(xx))]).T)
            .T[:, :2]
            .round()
            .astype(int)
        )
        inb = (
            (q[:, 1] >= 0)
            & (q[:, 1] < U.shape[0])
            & (q[:, 0] >= 0)
            & (q[:, 0] < U.shape[1])
        )
        hit = np.zeros(len(xx), bool)
        hit[inb] = near[q[inb, 1], q[inb, 0]]
        src_px.append(np.column_stack([xx[hit], yy[hit]]))
    up = lambda mk: cv2.resize(
        mk[y0:y1, x0:x1].astype(np.uint8), size, interpolation=cv2.INTER_NEAREST
    )
    aud = np.full((size[1], size[0], 3), 251, np.uint8)
    aud[up(U & H) > 0], aud[up(U & ~H) > 0], aud[up(H & ~U) > 0] = (
        (190, 190, 190),
        (235, 170, 120),
        (150, 180, 230),
    )
    cs, _ = cv2.findContours(up(H), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(canvas, cs, -1, (40, 90, 200), 2, cv2.LINE_AA)
    for i in want:
        z = found[i - 1]
        col = (215, 95, 20) if z["who"] == "code only" else (40, 90, 200)
        aud[up(z["mask"]) > 0] = col
        cs, _ = cv2.findContours(
            up(z["mask"]), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
        )
        for im in (canvas, aud):
            cv2.drawContours(im, cs, -1, col, 4, cv2.LINE_AA)
            cx, cy = int((z["x"] - x0) * Z), int((z["y"] - y0) * Z)
            cv2.circle(im, (cx, cy), 30, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(im, (cx, cy), 30, col, 4, cv2.LINE_AA)
            (tw, th), _ = cv2.getTextSize(str(i), cv2.FONT_HERSHEY_SIMPLEX, 1.1, 3)
            cv2.putText(
                im,
                str(i),
                (cx - tw // 2, cy + th // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.1,
                (20, 20, 20),
                3,
                cv2.LINE_AA,
            )
    # panel 1: the sheet as mounted, around the pixels that feed the code-only zones
    src = (
        np.vstack([s for s in src_px if len(s)])
        if any(len(s) for s in src_px)
        else np.column_stack([pp["xs"], pp["ys"]])
    )
    sx0, sy0 = np.maximum(src.min(0) - 3 * RES, 0)
    sx1, sy1 = src.max(0) + 3 * RES
    sheet = np.ascontiguousarray(
        photo[int(sy0 * K) : int(sy1 * K), int(sx0 * K) : int(sx1 * K)]
    )
    srcm = np.zeros(pp["shape"], np.uint8)
    srcm[src[:, 1], src[:, 0]] = 1
    srcm = cv2.morphologyEx(srcm, cv2.MORPH_CLOSE, d._disk(2))
    crop = cv2.resize(
        srcm[int(sy0) : int(sy1), int(sx0) : int(sx1)],
        (sheet.shape[1], sheet.shape[0]),
        interpolation=cv2.INTER_NEAREST,
    )
    cs, _ = cv2.findContours(crop, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(
        sheet, cs, -1, (215, 95, 20) if code_zone else (40, 90, 200), 3, cv2.LINE_AA
    )
    sheet = cv2.resize(
        sheet,
        (int(sheet.shape[1] * size[1] / sheet.shape[0]), size[1]),
        interpolation=cv2.INTER_CUBIC,
    )
    label(
        sheet,
        "sheet: outline = source of the code's zone"
        if code_zone
        else "sheet: outline = plant beside your zone",
    )
    label(canvas, "unfolded by the code; blue line = yours")
    label(aud, "audit: orange mine only, blue yours only")
    gap = np.full((size[1], 24, 3), 255, np.uint8)
    out = np.concatenate([sheet, gap, canvas, gap, aud], axis=1)
    path = os.path.join(
        HERE, "out", f"zone_{name}_{'-'.join(str(i) for i in want)}_private.png"
    )
    Image.fromarray(out).save(path)
    print(path, out.shape, "source pixels", len(src), "loose pieces", len(pp["loose"]))


if __name__ == "__main__":
    main()
