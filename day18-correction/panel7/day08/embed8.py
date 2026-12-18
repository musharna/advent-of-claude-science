# Text embeddings for Day 8 (CPU): all words8.py words, Day 8 panel words and truths, hoverfly prompts and group names.
# "a photo of <a/an word>" (Day 8 article rule: "an" before a lowercase vowel), L2-normalized. Output: txt_<model>.npz.
import signal
import sys

import numpy as np
import open_clip
import torch
from panel8 import a
from words8 import PANEL as P8
from words8 import SYN, truth_levels

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
torch.set_num_threads(6)
W = []
for s, p in P8.items():
    W += [p["word"], p["truth"], *SYN[p["word"]]]
    for lev in truth_levels(s).values():
        W += list(lev.values())
W += ["bee", "wasp", "fly", "flower", "hoverfly", "house fly", "blow fly"]
W = list(dict.fromkeys(W))
PR = [f"a photo of {a(w)}" for w in W]
for tag, name, pre in (
    ("clip_l14", "ViT-L-14-quickgelu", "openai"),
    ("bioclip2", "hf-hub:imageomics/bioclip-2", None),
):
    model, _, _ = open_clip.create_model_and_transforms(name, pretrained=pre)
    model.eval()
    tok = open_clip.get_tokenizer(name)
    with torch.no_grad():
        t = torch.nn.functional.normalize(
            model.encode_text(tok(PR)).float(), dim=-1
        ).numpy()
    np.savez(f"txt_{tag}.npz", words=np.array(W), prompts=np.array(PR), txt=t)
    print(tag, t.shape, flush=True)
print("DONE", flush=True)
