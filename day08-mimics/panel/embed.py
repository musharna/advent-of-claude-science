# Embed every photo in photos.csv with BioCLIP 2 and OpenAI CLIP ViT-L/14 (frozen); also the panel's prompt pairs.
# Output: emb_<model>.npz (img: N x D unit vectors in photos.csv order, txt: 2 per mimic x D in panel order, prompts).
# Usage (CUDA GPU): python embed.py
import csv
import signal
import sys

import numpy as np
import open_clip
import torch
from PIL import Image

from panel import PANEL, a

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
PROMPTS = [f"a photo of {a(p[k])}" for p in PANEL.values() for k in ("word", "truth")]
MODELS = {
    "bioclip2": ("hf-hub:imageomics/bioclip-2", None),
    "clip_l14": ("ViT-L-14-quickgelu", "openai"),
}
rows = list(csv.DictReader(open("photos.csv")))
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
    np.savez(f"emb_{tag}.npz", img=np.concatenate(out), txt=t, prompts=PROMPTS)
    print(tag, len(rows), flush=True)
