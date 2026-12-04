"""Flower masks: SAM 3 text prompt "flower" on each aligned visible photo; union of instances
scoring 0.4+. Needs a CUDA GPU and the gated facebook/sam3 weights (or SAM3_WEIGHTS=<local dir>).
Input: pairs/pairs.csv, pairs/<id>_vis.png. Output: pairs/<id>_mask.png (white = flower).
Usage: python masks.py"""

import csv, os
import numpy as np
import torch
from PIL import Image
from transformers import Sam3Model, Sam3Processor

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, "pairs", "pairs.csv"))))
    w = os.environ.get("SAM3_WEIGHTS", "facebook/sam3")
    model = Sam3Model.from_pretrained(w, dtype=torch.bfloat16).to("cuda").eval()
    proc = Sam3Processor.from_pretrained(w)
    for r in rows:
        im = Image.open(os.path.join(HERE, "pairs", f"{r['id']}_vis.png")).convert("RGB")
        inputs = proc(images=im, text="flower", return_tensors="pt").to("cuda")
        inputs["pixel_values"] = inputs["pixel_values"].to(torch.bfloat16)
        with torch.no_grad():
            out = model(**inputs)
        res = proc.post_process_instance_segmentation(
            out, threshold=0.4, mask_threshold=0.5, target_sizes=[im.size[::-1]]
        )[0]
        m = (
            res["masks"].bool().any(0).cpu().numpy()
            if len(res["masks"])
            else np.zeros(im.size[::-1], bool)
        )
        Image.fromarray((m * 255).astype(np.uint8)).save(
            os.path.join(HERE, "pairs", f"{r['id']}_mask.png")
        )
        print(r["id"], len(res["masks"]), f"{m.mean():.2f}", flush=True)


if __name__ == "__main__":
    main()
