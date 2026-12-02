"""Plant a fold of known angle in a straight control plant's sheet photo: cut the part below the narrowest
stem row (leaves whole, as render.clean_fold), fill with paper, paste it back rotated about the cut point.
Inputs: ../cutout/out/scores.csv placements, sheet photos, cutout masks, hand silhouettes.
Outputs in out/ctl/: <name>_planted.jpg, <name>_straight.jpg, <name>_A_planted.png, marks.json.
Usage: python planted_fold.py"""

import csv
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skeleton
import tape

d = skeleton.d
RES = d.RES
K = 4 / 3  # photo scale relative to the cutout frame
OUT = os.path.join(HERE, "out", "ctl")
ANGLES = (140, -140, 120, -120, 100, -100, 160, -160, 90, -90)


def lower_part(S):
    """(lower mask, cut point, tip, base) in the silhouette's own frame; render.clean_fold's cut rule."""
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
    lb, lt = lab[h - 1, int(round(base[0]))], lab[0, int(round(tip[0]))]
    below = np.arange(h)[:, None] >= cut
    if bool(lb) and lt != lb:
        ids = [
            i
            for i in range(1, lab.max() + 1)
            if i != lt and ndi.center_of_mass(lab == i)[0] >= cut
        ]
        lower = (S & np.isin(lab, ids)) | (S & (lab == 0) & below)
    else:
        lower = S & below
    return lower, p, tip, base


def placer(shape, row):
    theta, scale, top, left = (
        float(row["theta"]),
        float(row["scale"]),
        int(float(row["top"])),
        int(float(row["left"])),
    )

    def place(mask):
        T = d.warp(mask.astype(np.float32), theta, scale) > 0.5
        out = np.zeros(shape, bool)
        y0, x0 = max(0, top), max(0, left)
        y1, x1 = min(shape[0], top + T.shape[0]), min(shape[1], left + T.shape[1])
        out[y0:y1, x0:x1] = T[y0 - top : y1 - top, x0 - left : x1 - left]
        return out

    def point(S, q):
        dot = np.zeros(S.shape, np.uint8)
        cv2.circle(dot, (int(round(q[0])), int(round(q[1]))), 4, 1, -1)
        ys, xs = np.nonzero(place(dot > 0))
        if not len(ys):
            raise SystemExit(f"a mark of {row['name']} falls off the sheet")
        return np.array([xs.mean(), ys.mean()])

    return place, point


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = {
        r["name"]: r
        for r in csv.DictReader(
            open(os.path.join(HERE, "..", "cutout", "out", "scores.csv"))
        )
        if r["method"] == "A" and r["kind"] == "real"
    }
    refs = {d.ref_key(r): r for _, r in d.pairs()}
    marks = {}
    for name, S, hcm, _ in skeleton.control_picks():
        row = rows[name]
        key = row["sheet"]
        A, dE, _ = tape.delta(key)
        place, point = placer(A.shape, row)
        lower, p, tip, base = lower_part(S)
        T, Lw = place(S), place(lower)
        p_f, tip_f, base_f = point(S, p), point(S, tip), point(S, base)
        plantA = A & (cv2.dilate(T.astype(np.uint8), d._disk(8)) > 0)
        dl = ndi.distance_transform_edt(~Lw)
        du = ndi.distance_transform_edt(~(T & ~Lw))
        lowA = plantA & (dl <= du)
        ink = (dE > 20) & ~(cv2.dilate(lowA.astype(np.uint8), d._disk(4)) > 0)
        near = np.zeros(A.shape, np.uint8)
        cv2.circle(near, (int(p_f[0]), int(p_f[1])), int(RES), 1, -1)
        best = None
        for ang in ANGLES:
            R = cv2.getRotationMatrix2D((float(p_f[0]), float(p_f[1])), ang, 1.0)
            rot = (
                cv2.warpAffine(
                    lowA.astype(np.float32),
                    R,
                    (A.shape[1], A.shape[0]),
                    flags=cv2.INTER_LINEAR,
                )
                > 0.4
            )
            if rot.sum() < 0.97 * lowA.sum():
                continue  # swung off the sheet
            ov = int((rot & ink & (near == 0)).sum())
            if best is None or ov < best[0]:
                best = (ov, ang, rot, R)
            if ov == 0:
                break
        if best is None:
            raise SystemExit(
                f"{name}: no swing angle keeps the folded part on the sheet"
            )
        ov, ang, rot, R = best
        size = (int(round(A.shape[1] * K)), int(round(A.shape[0] * K)))
        photo = np.array(
            Image.open(refs[key]).convert("RGB").resize(size, Image.LANCZOS)
        )
        up = lambda mk: cv2.resize(
            mk.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST
        )
        hole = cv2.dilate(up(lowA), d._disk(5))
        filled = cv2.inpaint(photo, hole, 7, cv2.INPAINT_TELEA)
        Rk = cv2.getRotationMatrix2D((float(p_f[0] * K), float(p_f[1] * K)), ang, 1.0)
        patch = cv2.warpAffine(photo, Rk, size, flags=cv2.INTER_LINEAR)
        pm = (
            cv2.warpAffine(
                cv2.dilate(up(lowA), d._disk(2)).astype(np.float32),
                Rk,
                size,
                flags=cv2.INTER_LINEAR,
            )
            > 0.5
        )
        planted = np.where(pm[..., None], patch, filled)
        Image.fromarray(planted).save(
            os.path.join(OUT, f"{name}_planted.jpg"), quality=95
        )
        Image.fromarray(photo).save(
            os.path.join(OUT, f"{name}_straight.jpg"), quality=95
        )
        Image.fromarray((((A & ~lowA) | rot) * 255).astype(np.uint8)).save(
            os.path.join(OUT, f"{name}_A_planted.png")
        )
        base_rot = R @ np.array([base_f[0], base_f[1], 1.0])
        frac = float(lowA.sum()) / max(1, int(plantA.sum()))
        marks[name] = dict(
            key=key,
            tip=tip_f.tolist(),
            base_straight=base_f.tolist(),
            base_planted=base_rot.tolist(),
            point=p_f.tolist(),
            angle=ang,
            overlap_px=ov,
            folded_frac=round(frac, 3),
            hand_cm=round(hcm, 1),
        )
        print(
            name,
            key,
            "swing",
            ang,
            "overlap",
            ov,
            f"folded {frac:.0%}",
            "point",
            p_f.round(0),
            "tip",
            tip_f.round(0),
            "base",
            base_f.round(0),
            "->",
            base_rot.round(0),
            flush=True,
        )
    json.dump(marks, open(os.path.join(OUT, "marks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
