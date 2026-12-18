# Embed every photo in photos.csv with BioCLIP 2 and OpenAI CLIP ViT-L/14 (frozen); also the four text prompts.
# Output: emb_<model>.npz (img: N x D unit vectors in photos.csv order, txt: 4 x D, prompts).
# Usage (CUDA GPU): python embed.py [CSV SUFFIX]  (default photos.csv, no suffix)
import csv
import signal
import sys

import numpy as np
import open_clip
import torch
from PIL import Image

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
PROMPTS = [
    "a photo of a bee",
    "a photo of a wasp",
    "a photo of a fly",
    "a photo of a flower",
]
MODELS = {
    "bioclip2": ("hf-hub:imageomics/bioclip-2", None),
    "clip_l14": ("ViT-L-14-quickgelu", "openai"),
}
CSV, SUF = (sys.argv[1:3] + ["photos.csv", ""][len(sys.argv) - 1:])[:2]
rows = list(csv.DictReader(open(CSV)))
for tag, (name, pre) in MODELS.items():
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre)
    model = model.cuda().eval()
    tok = open_clip.get_tokenizer(name)
    out = []
    with torch.no_grad():
        for i in range(0, len(rows), 64):
            x = torch.stack(
                [tf(Image.open(r["file"]).convert("RGB")) for r in rows[i : i + 64]]
            ).cuda()
            out.append(
                torch.nn.functional.normalize(model.encode_image(x).float(), dim=-1)
                .cpu()
                .numpy()
            )
        t = (
            torch.nn.functional.normalize(
                model.encode_text(tok(PROMPTS).cuda()).float(), dim=-1
            )
            .cpu()
            .numpy()
        )
    np.savez(
        f"emb_{tag}{SUF}.npz",
        img=np.concatenate(out),
        txt=t,
        prompts=PROMPTS,
        scale=float(model.logit_scale.exp()),
    )
    print(tag, len(rows), flush=True)
