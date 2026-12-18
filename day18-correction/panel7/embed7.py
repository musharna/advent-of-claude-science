# Text embeddings for panel7 (PREREG.md): every word in words7.py (synonyms, truth levels incl. common and genus names,
# object words), the panel2/3/4/6 original prompts, and the 1,000 ImageNet class names; "a photo of <a/an word>",
# L2-normalized, CPU. Output: txt_<model>.npz (words, prompts, txt). Usage: python embed7.py
import signal
import sys

import numpy as np
import open_clip
import torch
from open_clip.zero_shot_metadata import IMAGENET_CLASSNAMES
from words7 import OBJECTS, PANELS, SYN, prompt, truth_levels

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
torch.set_num_threads(6)
W = []
for ws in SYN.values():
    W += ws
for o in OBJECTS.values():
    W.append(o[0])
for pan, P in PANELS.items():
    for s, p in P.items():
        W += [p["word"], p["truth"]]
        for lev in truth_levels(s, pan).values():
            W += list(lev.values())
W += [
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
]  # panel6
W += list(IMAGENET_CLASSNAMES)
W = list(dict.fromkeys(W))
PR = [prompt(w) for w in W]
print(len(W), "words", flush=True)
for tag, name, pre in (
    ("clip_l14", "ViT-L-14-quickgelu", "openai"),
    ("bioclip2", "hf-hub:imageomics/bioclip-2", None),
):
    model, _, _ = open_clip.create_model_and_transforms(name, pretrained=pre)
    model.eval()
    tok = open_clip.get_tokenizer(name)
    with torch.no_grad():
        t = np.concatenate(
            [
                torch.nn.functional.normalize(
                    model.encode_text(tok(PR[i : i + 128])).float(), dim=-1
                ).numpy()
                for i in range(0, len(PR), 128)
            ]
        )
    np.savez(f"txt_{tag}.npz", words=np.array(W), prompts=np.array(PR), txt=t)
    print(tag, t.shape, flush=True)
print("DONE", flush=True)
