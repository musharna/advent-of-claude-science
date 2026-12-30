"""Overlap of the pressed model's stem and leaves with the outline, with the leaf edges as measured and repaired."""

import json
import os

import numpy as np
import pose as PO

import extract as E  # noqa: E402  (pose.py adds the folder)
import press as P  # noqa: E402

real, K = E.extract(os.path.join(PO.MEASURE, "Lobelia_Siphilitica1.png"))
px, x0, yb = real["px_per_cm"] / 10, real["x_base_px"], real["y_base_px"]
S = K["plant"] & ~K["root"]
rows = np.zeros_like(S)
rows[int(round(yb - PO.SG.classify(real) * px)) : yb + 1] = True  # crown to the first flower
for name, repair in (("as measured", None), ("repaired", PO.clean_leaves)):
    spec = json.load(open(os.path.join(PO.MEASURE, "specimen_restored.json")))
    if repair:
        repair(spec)
    M = P.raster(PO.RS.build(spec, "pressed", seed=1)[0], px, S.shape, x0, yb)
    print(f"{name:12s} {P.overlap(S & rows, M & rows):.3f}")
