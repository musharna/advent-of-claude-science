# SAM 3 + MoGe-2 and the height rule; shared by depth_models.py (adds Depth Pro 2, DA3) and photo_points.py.
import numpy as np
from huggingface_hub import hf_hub_download
from moge.model.v2 import MoGeModel

from _sam3 import find, load

sam, proc = load()
moge = MoGeModel.from_pretrained(hf_hub_download("Ruicheng/moge-2-vitl-normal", "model.pt")).to("cuda").eval()


def h3d(m, pts, f):
    """-> (h3d, hplane, z_top, z_bot). h3d: distance between the median 3D point of the mask's top
    3% of rows and of its bottom 3%. hplane: base z-depth x mask pixel height / focal (no top depth)."""
    ys = np.where(m.any(1))[0]
    y0, y1 = ys.min(), ys.max()
    k = max(1, round(0.03 * (y1 - y0 + 1)))
    r = np.arange(m.shape[0])
    out = []
    for rows in ((r >= y0) & (r < y0 + k), (r > y1 - k) & (r <= y1)):
        p = pts[m & rows[:, None]]
        p = p[np.isfinite(p).all(1)]
        out.append(np.median(p, 0) if len(p) >= 5 else None)
    if out[0] is None or out[1] is None:
        return np.nan, np.nan, np.nan, np.nan
    return (float(np.linalg.norm(out[0] - out[1])), float(out[1][2] * (y1 - y0 + 1) / f),
            float(out[0][2]), float(out[1][2]))
