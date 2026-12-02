"""Run the unfolding pipeline on every plant. Bent plants: base and tip marked by eye (BENT). Straight
plants (cutout F1 at or over 0.85): marks at the two ends of the hand silhouette as placed on the sheet.
Inputs: ../cutout/out/scores.csv, ../cutout/masks/A/, out/sam3/, the hand silhouettes.
Outputs: out/lineup/<NAME>.npz (status, f1, folds, masks); prints one line per plant.
Usage: python run_all.py [NAME ...]"""

import csv
import os
import sys
import traceback
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import planted_fold
import zones

unfold, d = zones.unfold, zones.d
OUT = os.path.join(HERE, "out", "lineup")
BENT = dict(unfold.BATCH)
BENT["Siphilitica1"] = ("siphilitica", (690, 835), (578, 235))


def rows():
    with open(os.path.join(HERE, "..", "cutout", "out", "scores.csv")) as f:
        return {
            r["name"]: r
            for r in csv.DictReader(f)
            if r["method"] == "A" and r["kind"] == "real"
        }


def one(name):
    path = os.path.join(OUT, name + ".npz")
    if os.path.exists(path):
        return name, "cached"
    row = rows()[name]
    try:
        if name in BENT:
            key, b, t = BENT[name]
            how = "bent, marks by eye"
        elif float(row["f1"]) >= 0.85:
            key = row["sheet"]
            A = d.load_cut("A", key)
            sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
            S, _, _ = d.load_sil(sp[name])
            ys, xs = np.nonzero(S)
            _, point = planted_fold.placer(A.shape, row)

            # an end of the hand silhouette; where the placement puts it past the sheet edge,
            # the nearest row still on the sheet
            def end(sign):
                for step in range(0, 400, 5):
                    y = ys.max() - step if sign > 0 else ys.min() + step
                    near = xs[abs(ys - y) <= 2]
                    if not len(near):  # a gap between pieces of the silhouette
                        continue
                    try:
                        return tuple(point(S, (near.mean(), y)))
                    except SystemExit:
                        continue
                raise RuntimeError(
                    f"{name}: no end of the hand silhouette lands on the sheet"
                )

            b, t = end(+1), end(-1)  # root end, tip
            how = "straight, marks from the hand silhouette's ends"
        else:
            np.savez_compressed(path, status="not attempted")
            return name, "not attempted"
        C = zones.compute(name, key, b, t, variant="drop")
        np.savez_compressed(
            path,
            status="done",
            how=how,
            U=C["U"],
            H=C["H"],
            f1=C["r"]["f1"],
            folds=len(C["pp"]["turns"]),
        )
        return name, f"{how}: f1 {C['r']['f1']:.3f}, folds {len(C['pp']['turns'])}"
    except BaseException as e:  # recorded per plant, shown as failed in the picture
        if isinstance(e, KeyboardInterrupt):
            raise
        np.savez_compressed(path, status="failed", error=traceback.format_exc())
        return name, "FAILED: " + repr(e)[:200]


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sys.argv[1:] or sorted(rows())
    with Pool(min(4, len(names))) as pool:
        for name, msg in pool.imap_unordered(one, names):
            print(f"{name:20s} {msg}", flush=True)


if __name__ == "__main__":
    main()
