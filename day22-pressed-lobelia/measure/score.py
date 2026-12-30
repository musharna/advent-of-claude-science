#!/usr/bin/env python
"""Overlap of the first model (measured organs only) with the outline: stem and leaves, whole plant, each organ.
Run: python score.py OUTLINE.png specimen.json OUT_PREFIX   (writes _overlay.png and _score.json)"""

import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import extract as E
import press as P
import specimen_geom as SG


def score(sil_path, spec, prefix, seed=1, label="fitted"):
    real, K = E.extract(sil_path)
    px_mm = real["px_per_cm"] / 10.0
    px_cm = real["px_per_cm"]
    x0, yb = real["x_base_px"], real["y_base_px"]
    S = K["plant"] & ~K["root"]
    zf_real = SG.classify(real)
    y_f = int(round(yb - zf_real * px_mm))
    items, _ = SG.build(spec, "pressed", seed=seed)
    M = P.raster(items, px_mm, S.shape, x0, yb)
    M[yb + 1 :] = False
    veg = np.zeros_like(S)
    veg[y_f : yb + 1] = True
    out = {
        "label": label,
        "px_per_cm": px_cm,
        "lowest_flower_node_mm": round(zf_real, 1),
        "vegetative_rows_overlap": round(P.overlap(S & veg, M & veg), 4),
        "whole_aerial_overlap": round(P.overlap(S, M), 4),
        "inflorescence_rows_overlap": round(P.overlap(S & ~veg, M & ~veg), 4),
        "silhouette_aerial_cm2": round(S.sum() / px_cm**2, 2),
        "model_cm2": round(M.sum() / px_cm**2, 2),
    }
    # uncovered silhouette and overshoot, with a 1 px tolerance on the edge
    miss = S & ~ndi.binary_dilation(M, iterations=1)
    over = M & ~ndi.binary_dilation(S, iterations=1)
    for name, m in (("uncovered", miss), ("overshoot", over)):
        lab, n = ndi.label(m)
        a = ndi.sum(m, lab, range(1, n + 1)) / px_cm**2 if n else np.array([])
        out[f"{name}_cm2"] = round(float(a.sum()), 3)
        out[f"{name}_pieces_over_0.05cm2"] = int((a > 0.05).sum())
        out[f"{name}_largest_cm2"] = round(float(a.max()), 3) if n else 0.0
    if label == "fitted":  # per organ: the organ's own pixels vs its own pressed mesh
        per = []
        for k, o in enumerate(real["organs"]):
            mine = [it for it in items if it["organ"] == k]
            mk = P.raster(mine, px_mm, S.shape, x0, yb)
            per.append(
                {
                    "id": k,
                    "kind": o["kind"],
                    "merged": o["merged"],
                    "overlap": round(P.overlap(K["owner"] == k + 1, mk), 3),
                }
            )
        out["organs"] = per
        out["unassigned_pieces_over_0.05cm2"] = 0  # extract.py raises on any such piece
        out["slivers_cm2"] = real["sliver_area_cm2"]
        out["root_cm2_excluded"] = real["root_area_cm2"]
        out["excluded_other"] = [e for e in real["excluded"]]
    # overlay figure
    H, W = S.shape
    pan = []
    for kind in ("sil", "model", "diff"):
        im = np.full((H, W, 3), 255, np.uint8)
        if kind == "sil":
            im[K["plant"]] = (200, 200, 200)
            im[S] = (25, 25, 25)
        elif kind == "model":
            im[M] = (25, 25, 25)
        else:
            im[S & M] = (150, 150, 150)
            im[S & ~M] = (215, 40, 40)
            im[M & ~S] = (40, 90, 220)
        pan.append(np.array(Image.fromarray(im).resize((W * 2, H * 2), Image.NEAREST)))
    can = Image.fromarray(np.concatenate(pan, 1))
    d = ImageDraw.Draw(can)
    for i, t in enumerate(
        (
            "silhouette (roots gray, not scored)",
            f"pressed 3D model ({label})",
            "red: silhouette only   blue: model only",
        )
    ):
        d.text((i * W * 2 + 12, 2 * H - 28), t, fill=(0, 0, 0))
    d.line([(0, 2 * y_f), (3 * W * 2, 2 * y_f)], fill=(0, 160, 0), width=1)
    can.save(f"{prefix}_overlay.png")
    json.dump(out, open(f"{prefix}_score.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    spec = json.load(open(a[1]))
    res = score(a[0], spec, a[2], label="generic" if "--generic" in a else "fitted")
    for k, v in res.items():
        if k == "organs":
            for o in v:
                print(
                    f"  organ {o['id']:2d} {o['kind']:7s} overlap {o['overlap']:.3f}{' merged' if o['merged'] else ''}"
                )
        elif k != "excluded_other":
            print(f"{k}: {v}")
