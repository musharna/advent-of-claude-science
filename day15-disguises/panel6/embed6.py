# Embed panel6 photos (all.csv) and prompts with CLIP ViT-L/14 and BioCLIP 2, as panel3 screen.py (batches of 64,
# L2-normalized, prompt "a photo of <a/an word>"). Photos from panel3 reuse panel3's embeddings (same files, same models);
# new photos are embedded here (CPU gave the same vectors as panel3's GPU run to 1e-5 on a 64-photo check).
# Usage: python embed6.py [cpu|cuda]. Output: emb_<model>.npz (img rows in all.csv order, txt, prompts, words).
import signal
import sys

import numpy as np
import open_clip
import pandas as pd
import torch
from PIL import Image

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(5400)
a = lambda w: ("an " if w[0] in "aeiou" else "a ") + w
WORDS = [
    "seaweed",
    "fish",
    "seahorse",
    "pipefish",
    "frogfish",
    "sea dragon",
    "bird droppings",
    "caterpillar",
    "moth",
    "spider",
]
PROMPTS = [f"a photo of {a(w)}" for w in WORDS]
DEV, P3 = (
    (sys.argv[1] if len(sys.argv) > 1 else "cpu"),
    "/home/mjarnold/advent-work/mimics/panel3",
)
torch.set_num_threads(6)
P = pd.read_csv("all.csv")
p3 = pd.read_csv(f"{P3}/photos.csv")
row3 = {f"{P3}/{f}": i for i, f in enumerate(p3.file)}
old = P.source.eq("panel3").values
new = np.where(~old)[0]
assert all(f in row3 for f in P.file[old]), (
    "panel3 photo missing from panel3 photos.csv"
)
for tag, name, pre in (
    ("clip_l14", "ViT-L-14-quickgelu", "openai"),
    ("bioclip2", "hf-hub:imageomics/bioclip-2", None),
):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre)
    model = model.to(DEV).eval()
    tok = open_clip.get_tokenizer(name)
    F = P.file.values[new]
    with torch.no_grad():
        e_new = np.concatenate(
            [
                torch.nn.functional.normalize(
                    model.encode_image(
                        torch.stack(
                            [tf(Image.open(f).convert("RGB")) for f in F[i : i + 64]]
                        ).to(DEV)
                    ).float(),
                    dim=-1,
                )
                .cpu()
                .numpy()
                for i in range(0, len(F), 64)
            ]
        )
        t = (
            torch.nn.functional.normalize(
                model.encode_text(tok(PROMPTS).to(DEV)).float(), dim=-1
            )
            .cpu()
            .numpy()
        )
    e = np.zeros((len(P), e_new.shape[1]), np.float32)
    e[new] = e_new
    e[old] = np.load(f"{P3}/emb_{tag}.npz")["img"][[row3[f] for f in P.file[old]]]
    np.savez(f"emb_{tag}.npz", img=e, txt=t, prompts=PROMPTS, words=WORDS)
    print(tag, e.shape, len(new), "embedded here", flush=True)
print("DONE", flush=True)
