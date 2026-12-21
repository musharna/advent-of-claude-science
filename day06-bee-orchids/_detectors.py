# Detector helpers. OWLv2 was trained on images padded to a square with gray (0.5) at the bottom and right;
# transformers 5.x pads with black, so gray_square pads first (pass do_rescale=False) and the processor's does nothing.
# check_box_head stops if Grounding DINO's decoder box head did not load from the checkpoint (transformers 5.17).
import numpy as np
import torch
from huggingface_hub import hf_hub_download
from safetensors import safe_open


def gray_square(im):
    a = np.asarray(im, dtype=np.float32) / 255
    h, w, _ = a.shape
    sq = np.full((max(h, w), max(h, w), 3), 0.5, np.float32)
    sq[:h, :w] = a
    return sq


def check_box_head(gm, gid):
    f = safe_open(hf_hub_download(gid, "model.safetensors"), "pt")
    sd = gm.state_dict()
    keys = [k for k in f.keys() if k.startswith("model.decoder.bbox_embed.0.")]
    assert len(keys) == 6, keys
    for k in keys:
        assert torch.equal(f.get_tensor(k), sd[k].cpu()), (
            f"{k} differs from the checkpoint"
        )
