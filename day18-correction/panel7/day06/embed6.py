# Day 6 text embeddings (CPU): insect words, "flower", every truth name in words6.levels; "a photo of <a/an word>".
import signal
import sys

import numpy as np
import open_clip
import pandas as pd
import torch
from words6 import INSECT, a, levels

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1800)
torch.set_num_threads(6)
taxa = sorted(
    set(
        pd.read_csv(
            "/home/mjarnold/advent-of-claude-science/day06-bee-orchids/heldout.csv"
        ).taxon
    )
)
W = INSECT + ["flower"] + [n for lev in levels(taxa).values() for n in lev.values()]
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
