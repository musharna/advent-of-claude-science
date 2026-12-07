# Tree height from one photo with three depth models, same SAM 3 tree mask for all.
# Input: results/compare_input.csv (scored trees' usable photos). Output: results/compare_models.csv.
# Usage (CUDA GPU): PYTHONPATH=~/pylibs/moge:ran_scripts TORCH_HOME=... python compare_models.py
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)

import time

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps

from depth_models import (
    backproject,
    da3,
    dp2,
    dp2_tf,
    exif_fpx,
    find,
    h3d,
    moge,
    proc,
    put,
    sam,
)

inp = pd.read_csv("results/compare_input.csv")
rows, t0 = [], time.time()
for n, r in enumerate(inp.itertuples()):
    im = Image.open(r.path)
    if r.reader == "measure_exif.py":
        im = ImageOps.exif_transpose(im)
    im = im.convert("RGB")
    if r.rot:
        im = im.rotate(r.rot, expand=True)
    W, H = im.size
    masks, _, _ = find(sam, proc, im, "tree", 0.5)
    m = masks[np.argmax(masks.reshape(len(masks), -1).sum(1))]
    ys = np.where(m.any(1))[0]
    res = dict(
        site=r.site,
        oid=r.oid,
        photo=r.photo,
        lidar_h=r.lidar_h,
        h_asrun=r.h3d,
        mask_dy=int(abs(ys.min() - r.y0) + abs(ys.max() - r.y1)),
        W=W,
        H=H,
    )
    f_exif = exif_fpx(r.path, W, H) if r.reader == "measure_exif.py" else None
    res["f_exif"] = f_exif
    t = torch.from_numpy(np.asarray(im, np.float32) / 255).permute(2, 0, 1).cuda()
    with torch.no_grad():
        o = moge.infer(t)
    f_moge = float(o["intrinsics"][0, 0]) * W
    res["f_moge"] = f_moge
    put(res, "moge2", h3d(m, o["points"].float().cpu().numpy(), f_moge))
    if f_exif:
        fov_x = float(np.degrees(2 * np.arctan(W / 2 / f_exif)))
        with torch.no_grad():
            o = moge.infer(t, fov_x=fov_x)
        put(res, "moge2_exif", h3d(m, o["points"].float().cpu().numpy(), f_exif))
    x = dp2_tf(np.asarray(im))
    for key, f in (("dp2", None), ("dp2_exif", f_exif)):
        if key == "dp2_exif" and not f_exif:
            continue
        p = dp2.infer(x, f_px=f)
        fp = float(p["focallength_px"])
        put(res, key, h3d(m, backproject(p["depth"].float().cpu().numpy(), fp), fp))
        if key == "dp2":
            res["f_dp2"] = fp
    # DA3 metric: depth = focal(px, at its working resolution) * output / 300. It has no focal
    # estimator, so it is given MoGe-2's focal (and the EXIF focal where there is one).
    pr = da3.inference([im])
    d = torch.from_numpy(pr.depth[0])[None, None].float()
    wp = pr.depth.shape[2]
    d = F.interpolate(d, size=(H, W), mode="bilinear", align_corners=False)[
        0, 0
    ].numpy()
    for key, f in (("da3", f_moge), ("da3_exif", f_exif)):
        if f:
            put(res, key, h3d(m, backproject(d * (f * wp / W) / 300, f), f))
    rows.append(res)
    print(
        f"{n + 1}/{len(inp)} {r.photo} {time.time() - t0:.0f}s "
        + " ".join(f"{k}={res[k]:.1f}" for k in ("lidar_h", "moge2", "dp2", "da3")),
        flush=True,
    )
    if n % 25 == 0:
        pd.DataFrame(rows).to_csv("results/compare_models.csv", index=False)
pd.DataFrame(rows).to_csv("results/compare_models.csv", index=False)
print("COMPARE_DONE", len(rows), flush=True)
