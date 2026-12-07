# Shared by compare_models.py: SAM 3, MoGe-2, Depth Pro 2 H+, DA3 metric, and the height rule.
import numpy as np
import torch

from depth_anything_3.api import DepthAnything3
from depth_pro_2.model import create_model_and_transforms
from depth_pro_2.utils import fpx_from_f35
from PIL import ExifTags, Image, ImageOps

from sam_moge import find, h3d, moge, proc, sam  # noqa: F401  (re-exported)

dp2, dp2_tf = create_model_and_transforms("depthpro2-h", device="cuda")
da3 = DepthAnything3.from_pretrained("depth-anything/DA3METRIC-LARGE").to("cuda").eval()


def put(res, key, vals):
    for suf, v in zip(("", "_plane", "_ztop", "_zbot"), vals):
        res[key + suf] = v


def backproject(z, f):
    """Pinhole points (H, W, 3) from z-depth and focal length in pixels, principal point at the center."""
    H, W = z.shape
    u, v = np.meshgrid(np.arange(W) + 0.5 - W / 2, np.arange(H) + 0.5 - H / 2)
    return np.stack([u * z / f, v * z / f, z], -1)


def exif_fpx(path, W, H):
    f35 = (
        Image.open(path)
        .getexif()
        .get_ifd(ExifTags.IFD.Exif)
        .get(ExifTags.Base.FocalLengthIn35mmFilm)
    )
    return fpx_from_f35(W, H, float(f35)) if f35 else None


