"""Base and tip marks: `snap` moves a mark onto the nearest cutout pixel. main unfolds three sheets
from base and tip marked by eye on the cutout (MARKS) and scores them strict and angle-free.
Inputs: ../cutout/masks/A/<sheet>.png, ../cutout/out/scores.csv, the hand silhouettes.
Outputs: out/pilot.csv, out/pilot_<name>.png (cutout | code's unfold | hand silhouette).
Usage: python marks.py"""

import csv
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render

d = render.d
MARKS = {  # name: (sheet key, base xy, tip xy) in the 30 px/cm cutout frame
    "Siphilitica1": ("siphilitica", (690, 835), (578, 235)),
    "Puberula1": ("puberula", (262, 1035), (650, 570)),
    "Glandulosa1": ("glandulosa", (452, 1290), (1040, 1035)),
}


def snap(M, p):
    ys, xs = np.nonzero(M)
    k = np.argmin((xs - p[0]) ** 2 + (ys - p[1]) ** 2)
    return np.array([float(xs[k]), float(ys[k])])


def main():
    day1 = {
        r["name"]: float(r["f1"])
        for r in csv.DictReader(
            open(os.path.join(HERE, "..", "cutout", "out", "scores.csv"))
        )
        if r["method"] == "A"
    }
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    rows = []
    with Pool(8) as pool:
        for name, (key, base, tip) in MARKS.items():
            M = d.load_cut("A", key)
            S, hcm, _ = d.load_sil(sp[name])
            b, t = snap(M, base), snap(M, tip)
            pp = render.prep(M, b, t)
            strict, free, dd = render.score_both(S, pp, pool)
            U = render.render(pp)
            Uf = render.render(pp, dd) if dd else U
            rows.append(
                dict(
                    name=name,
                    height_cm=round(hcm, 1),
                    day1=round(day1[name], 3),
                    turns=len(pp["turns"]),
                    joined=pp["overlap"],
                    strict=round(strict["f1"], 3),
                    angle_free=round(free["f1"], 3),
                    angle_moved=";".join(str(x) for x in dd),
                    code_height_cm=round(
                        max(np.ptp(np.nonzero(U)[0]), np.ptp(np.nonzero(U)[1]))
                        / render.RES,
                        1,
                    ),
                )
            )
            print(rows[-1], flush=True)
            BG = (251, 250, 247)

            def pic(mask, col):
                ys, xs = np.nonzero(mask)
                mm = mask[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
                im = np.zeros(mm.shape + (3,), np.uint8)
                im[:] = BG
                im[mm] = col
                return im

            plant = np.zeros(M.shape, bool)
            plant[pp["ys"], pp["xs"]] = True
            a = pic(plant, (122, 118, 110))
            # stand the code's result upright like the hand silhouette, using the placement found
            Tm = d.warp(S.astype(np.float32), free["theta"], free["scale"]) > 0.5
            ang = -free["theta"]
            R = cv2.getRotationMatrix2D((Uf.shape[1] / 2, Uf.shape[0] / 2), -ang, 1.0)
            c, s_ = abs(R[0, 0]), abs(R[0, 1])
            Wn, Hn = (
                int(Uf.shape[1] * c + Uf.shape[0] * s_) + 2,
                int(Uf.shape[1] * s_ + Uf.shape[0] * c) + 2,
            )
            R[0, 2] += Wn / 2 - Uf.shape[1] / 2
            R[1, 2] += Hn / 2 - Uf.shape[0] / 2
            Ur = cv2.warpAffine(Uf.astype(np.float32), R, (Wn, Hn)) > 0.4
            b_ = pic(Ur, (201, 102, 43))
            c_ = pic(S, (63, 111, 181))
            H = 1300
            tiles = [
                cv2.resize(
                    x,
                    (max(1, int(x.shape[1] * H / x.shape[0])), H),
                    interpolation=cv2.INTER_AREA,
                )
                for x in (a, b_, c_)
            ]
            gap = np.zeros((H, 80, 3), np.uint8)
            gap[:] = BG
            Image.fromarray(
                np.concatenate([tiles[0], gap, tiles[1], gap, tiles[2]], axis=1)
            ).save(os.path.join(HERE, "out", f"pilot_{name}.png"))
    with open(os.path.join(HERE, "out", "pilot.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
