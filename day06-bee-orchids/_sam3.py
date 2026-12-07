"""SAM 3 on the desktop, run by bin/_remote.py in the assetgen env (setup-local-models.sh sam3). Meta's SAM Licence:
commercial use allowed; military, weapons and ITAR-controlled uses are not.

  segment IMAGE INSTANCES.npz --text "car" [--threshold 0.5]
  frames UNIONS.npz IMAGE... --text person [--text car ...] [--threshold 0.5]

segment: every instance of what the words name; INSTANCES.npz holds each one's mask (bool H×W), box (x0,y0,x1,y1) and
score. frames: for each word and each image, the union of its instances (unions[word, image] bool H×W) and their
count — the clean-plate check's view of what is in a video's frames. Prints its facts as one JSON line on stderr. The
masks are judged back on the laptop (asset_desktop.py, _segcheck.py, _platecheck.py)."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"  # the pinned local copy only
W = Path.home() / ".cache/asset-gen/weights/sam3"


def die(msg):
    print(f"sam3: {msg}", file=sys.stderr)
    sys.exit(1)


def load():
    import torch
    from transformers import Sam3Model, Sam3Processor

    if not (W / "model.safetensors").is_file():
        die(f"SAM 3 missing from {W} — run: bin/setup-local-models.sh sam3")
    model = Sam3Model.from_pretrained(W, dtype=torch.bfloat16).to("cuda").eval()
    return model, Sam3Processor.from_pretrained(W)


def find(model, proc, im, text, threshold):
    """-> (masks N×H×W bool, scores N, boxes N×4) for every instance of text in the PIL image."""
    import numpy as np
    import torch

    inputs = proc(images=im, text=text, return_tensors="pt").to("cuda")
    inputs["pixel_values"] = inputs["pixel_values"].to(torch.bfloat16)
    with torch.no_grad():
        out = model(**inputs)
    r = proc.post_process_instance_segmentation(
        out, threshold=threshold, mask_threshold=0.5, target_sizes=[im.size[::-1]]
    )[0]
    if not len(r["masks"]):
        return np.zeros((0, im.height, im.width), bool), np.zeros(0), np.zeros((0, 4))
    return (
        r["masks"].bool().cpu().numpy(),
        r["scores"].float().cpu().numpy(),
        r["boxes"].float().cpu().numpy(),
    )


def facts(t0, **kw):
    import torch

    kw.update(
        {
            "model": "facebook/sam3",
            "gpu_gib": round(torch.cuda.max_memory_allocated() / 2**30, 2),
            "s": round(time.time() - t0, 1),
        }
    )
    print("sam3: " + json.dumps(kw), file=sys.stderr)


def segment(a):
    import numpy as np
    from PIL import Image

    t0 = time.time()
    model, proc = load()
    im = Image.open(a.image).convert("RGB")
    masks, scores, boxes = find(model, proc, im, a.text, a.threshold)
    np.savez_compressed(a.instances, masks=masks, scores=scores, boxes=boxes)
    facts(
        t0,
        text=a.text,
        instances=int(len(masks)),
        scores=[round(float(s), 3) for s in scores],
        size=f"{im.width}x{im.height}",
    )


def frames(a):
    import numpy as np
    from PIL import Image

    t0 = time.time()
    model, proc = load()
    ims = [Image.open(p).convert("RGB") for p in a.images]
    if len({im.size for im in ims}) != 1:
        die("the frames must all be the same size")
    w, h = ims[0].size
    unions = np.zeros((len(a.text), len(ims), h, w), bool)
    counts = np.zeros((len(a.text), len(ims)), int)
    for i, t in enumerate(a.text):
        for j, im in enumerate(ims):
            m, _, _ = find(model, proc, im, t, a.threshold)
            unions[i, j] = m.any(0) if len(m) else False
            counts[i, j] = len(m)
    np.savez_compressed(a.unions, unions=unions, counts=counts, words=np.array(a.text))
    facts(t0, words=a.text, frames=len(ims), counts=counts.tolist(), size=f"{w}x{h}")


def main():
    ap = argparse.ArgumentParser(prog="_sam3.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("segment")
    s.add_argument("image")
    s.add_argument("instances")
    s.add_argument("--text", required=True)
    s.add_argument("--threshold", type=float, default=0.5)
    s.set_defaults(fn=segment)
    f = sub.add_parser("frames")
    f.add_argument("unions")
    f.add_argument("images", nargs="+")
    f.add_argument("--text", action="append", required=True)
    f.add_argument("--threshold", type=float, default=0.5)
    f.set_defaults(fn=frames)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
