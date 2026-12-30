"""Presses a model in software: fills its faces on the plane of the sheet, at the outline's resolution.
overlap() is the shared area of two masks over their combined area (1 = identical)."""

import cv2
import numpy as np

import specimen_geom as SG


def raster(items, px_mm, shape, x0_px, y_base_px, kinds=None):
    """Fill the projection of the items' faces. Pixel centers sit at integer coordinates."""
    img = np.zeros(shape, np.uint8)
    SH = 4
    for it in items:
        if kinds is not None and it["kind"] not in kinds:
            continue
        V = SG.world_vertices(it)
        px = np.stack([V[:, 0] * px_mm + x0_px, y_base_px - V[:, 2] * px_mm], -1)
        q = np.round(px * (1 << SH)).astype(np.int32)
        mats = it["mb"].mat
        tris = []
        for f, m in zip(it["mb"].f, mats):
            if m == SG.G.M_HAIR:
                continue
            tris.append(f[:3])
            if len(f) == 4:
                tris.append((f[0], f[2], f[3]))
        # one triangle at a time: a single fillPoly call fills by even-odd, so overlapping faces
        # (front and back of a tube) would cancel
        for tri in q[np.array(tris, np.int64)]:
            cv2.fillConvexPoly(img, tri, 1, shift=SH)
    return img.astype(bool)


def overlap(a, b):
    u = int((a | b).sum())
    if u == 0:
        raise ValueError("overlap of two empty masks")
    return int((a & b).sum()) / u
