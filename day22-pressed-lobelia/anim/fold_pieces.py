"""The folded outline as pieces, with the turn that unfolds each one, from the Day 1 code.
Needs the Day 1 masks of the sheet photo, which are not in this repository; its output fold.npz is.
fold.npz: seg (piece per pixel, -1 = none), G (piece -> unfolded frame), H (hand outline), theta."""

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D1 = os.path.join(ROOT, "day01-lobelia-silhouettes", "unfold")
sys.path.insert(0, D1)
import zone_view  # noqa: E402

zones = zone_view.zones
C = zones.compute("Siphilitica1", "siphilitica", (690, 835), (578, 235), variant="drop")
pp, L, U, H = C["pp"], C["L"], C["U"], C["H"]
G = zone_view.mats(pp, C["shape0"], C["theta"])
seg = np.full(L["A"].shape, -1, int)
seg[pp["ys"], pp["xs"]] = pp["seg"]
print(
    "pieces",
    len(G),
    "theta deg",
    np.degrees(np.ravel(C["theta"])),
    [int((seg == k).sum()) for k in range(len(G))],
)
print("frame", seg.shape, U.shape, H.shape)
print({k: (np.shape(v) if not np.isscalar(v) else v) for k, v in pp.items()})
np.savez_compressed(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "fold.npz"),
    seg=seg,
    G=np.array(G, float),
    H=H,
    U=U,
    P=pp["P"],
    theta=C["theta"],
)
