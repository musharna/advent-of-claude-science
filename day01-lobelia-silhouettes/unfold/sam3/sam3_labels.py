"""SAM 3 text prompts (stem, leaf, flower, tape) on sheet photos, one model load. Needs a CUDA GPU and
transformers with Sam3Model; weights: facebook/sam3 (Meta SAM License).
  python sam3_labels.py LIST.tsv OUTDIR   (LIST: image<TAB>tag per line) -> OUTDIR/<tag>_<word>.npz"""

import os
import sys

import numpy as np
import torch
from PIL import Image
from transformers import Sam3Model, Sam3Processor

WEIGHTS = os.environ.get("SAM3_WEIGHTS", "facebook/sam3")
WORDS = ("stem", "leaf", "flower", "tape")
THRESHOLD = 0.4


def find(model, proc, im, text):
    """(masks N x H x W bool, scores N, boxes N x 4) for every instance of text in the image."""
    inputs = proc(images=im, text=text, return_tensors="pt").to("cuda")
    inputs["pixel_values"] = inputs["pixel_values"].to(torch.bfloat16)
    with torch.no_grad():
        out = model(**inputs)
    r = proc.post_process_instance_segmentation(
        out, threshold=THRESHOLD, mask_threshold=0.5, target_sizes=[im.size[::-1]]
    )[0]
    if not len(r["masks"]):
        return np.zeros((0, im.height, im.width), bool), np.zeros(0), np.zeros((0, 4))
    return (
        r["masks"].bool().cpu().numpy(),
        r["scores"].float().cpu().numpy(),
        r["boxes"].float().cpu().numpy(),
    )


def main():
    rows = [ln.rstrip("\n").split("\t") for ln in open(sys.argv[1]) if ln.strip()]
    model = Sam3Model.from_pretrained(WEIGHTS, dtype=torch.bfloat16).to("cuda").eval()
    proc = Sam3Processor.from_pretrained(WEIGHTS)
    for path, tag in rows:
        im = Image.open(path).convert("RGB")
        for w in WORDS:
            masks, scores, boxes = find(model, proc, im, w)
            np.savez_compressed(
                os.path.join(sys.argv[2], f"{tag}_{w}.npz"),
                masks=masks,
                scores=scores,
                boxes=boxes,
            )
            print(tag, w, len(masks), flush=True)


if __name__ == "__main__":
    main()
