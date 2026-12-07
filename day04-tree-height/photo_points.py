# One photo -> SAM 3 tree mask + MoGe-2 metric points, for the workflow figure.
# Usage (CUDA GPU): PYTHONPATH=~/pylibs/moge:ran_scripts python photo_points.py PHOTO.jpg OUT.npz [--exif]
import sys
import numpy as np, torch
from PIL import Image, ImageOps
from sam_moge import find, h3d, moge, proc, sam
path, out = sys.argv[1], sys.argv[2]
im = Image.open(path)
if "--exif" in sys.argv:
    im = ImageOps.exif_transpose(im)
im = im.convert("RGB")
W, H = im.size
masks, _, _ = find(sam, proc, im, "tree", 0.5)
m = masks[np.argmax(masks.reshape(len(masks), -1).sum(1))]
t = torch.from_numpy(np.asarray(im, np.float32) / 255).permute(2, 0, 1).cuda()
with torch.no_grad():
    o = moge.infer(t)
pts = o["points"].float().cpu().numpy()
f = float(o["intrinsics"][0, 0]) * W
h = h3d(m, pts, f)
np.savez_compressed(out, img=np.asarray(im), mask=m, points=pts.astype(np.float32), f=f, h3d=h[0])
ys = np.where(m.any(1))[0]
print("height", h, "top_in", ys.min() / H, "bot_in", (H - 1 - ys.max()) / H, "area", m.mean(),
      "n_masks", len(masks))
