"""Illustration: C. purpurata form directions learned in IP-Adapter's image-encoder space (OpenCLIP ViT-H, the U2b
rule-B Flickr rows, group-balanced means as in score_transfer.py), added to base photos of other orchids and decoded
with SDXL + IP-Adapter (fixed seed per row, so only the direction changes).
Usage (jobd GPU, plantdreamer env): python -s transfer/ipa_morph.py BASES.csv OUTDIR
BASES.csv: name,path,prompt. Outputs OUTDIR/<name>_<form>_<k>.png and OUTDIR/directions.npz."""

import csv
import json
import os
import signal
import sys

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(3 * 3600)
import numpy as np
import torch
from diffusers import StableDiffusionXLImg2ImgPipeline, StableDiffusionXLPipeline
from PIL import Image
from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection

BULK = "/mnt/c/advent-bulk/purpurata"
FORMS = {"sanguinea": ("lipcolor", "sanguinea"), "coerulea": ("lipcolor", "slate"),
         "semialba": ("lipcolor", "semialba"), "flammea": ("petal", "flammea")}
KS = tuple(float(k) for k in os.environ.get("KS", "0,1,2,3").split(","))  # multiples of the average purpurata form-minus-species difference
SEED, STEPS, IP_SCALE = 7, 30, float(os.environ.get("IP_SCALE", 0.8))
STRENGTH = float(os.environ.get("STRENGTH", 0))  # > 0: start from the base photo (img2img) to keep the same plant
dev = "cuda"
out_dir = sys.argv[2]
os.makedirs(out_dir, exist_ok=True)

enc = CLIPVisionModelWithProjection.from_pretrained("h94/IP-Adapter", subfolder="models/image_encoder",
                                                    torch_dtype=torch.float16).to(dev).eval()
proc = CLIPImageProcessor()


@torch.no_grad()
def embed(paths, bs=64):
    out = []
    for b in range(0, len(paths), bs):
        ims = [Image.open(p).convert("RGB") for p in paths[b : b + bs]]
        x = proc(images=ims, return_tensors="pt").pixel_values.to(dev, torch.float16)
        out.append(enc(x).image_embeds.float().cpu().numpy())
    return np.concatenate(out)


# ---- directions from the U2b rule-B rows
man = list(csv.DictReader(open("data/manifest_U2b.csv")))
RB = json.load(open("results/results_U2bB.json"))["primary"]
G = np.load("results/results_U2bB_groups.npz")["G2"]
IDX = {ax: np.array(RB[ax]["_idx"]) for ax in ("lipcolor", "petal")}
ALL = np.unique(np.concatenate(list(IDX.values())))
Z = np.zeros((len(man), 1024), np.float32)
Z[ALL] = embed([f"{BULK}/{man[i]['id']}.jpg" for i in ALL])
Zn = Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-9)


def gb(rows):
    g = G[rows]
    return np.mean([Zn[rows[g == k]].mean(0) for k in np.unique(g)], 0)


m = gb(ALL)
D = {}
for f, (ax, c) in FORMS.items():
    rows = IDX[ax][np.array([man[i][ax] for i in IDX[ax]]) == c]
    D[f] = gb(rows) - m
    print(f, len(rows), "rows; |diff|", round(float(np.linalg.norm(D[f])), 3), flush=True)
np.savez(f"{out_dir}/directions.npz", **{f: v for f, v in D.items()}, species_mean=m)
del enc
torch.cuda.empty_cache()

# ---- generation
enc = CLIPVisionModelWithProjection.from_pretrained("h94/IP-Adapter", subfolder="models/image_encoder",
                                                    torch_dtype=torch.float16).to(dev).eval()
pipe = (StableDiffusionXLImg2ImgPipeline if STRENGTH > 0 else StableDiffusionXLPipeline).from_pretrained(os.path.expanduser("~/orchid-sdxl/models/sdxl-base-1.0"),
                                                 image_encoder=enc, torch_dtype=torch.float16, variant="fp16").to(dev)
pipe.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter_sdxl_vit-h.safetensors",
                     image_encoder_folder=None)
pipe.set_ip_adapter_scale(IP_SCALE)
neg = "painting, illustration, drawing, text, watermark, blurry, distorted, extra petals"
for b in csv.DictReader(open(sys.argv[1])):
    e = embed([b["path"]])[0]
    base_img = Image.open(b["path"]).convert("RGB")
    sc = 1024 / max(base_img.size)
    base_img = base_img.resize((round(base_img.width * sc / 8) * 8, round(base_img.height * sc / 8) * 8))
    en = e / np.linalg.norm(e)
    for f in FORMS:
        for k in KS:
            v = en + k * D[f]
            v = v / np.linalg.norm(v) * np.linalg.norm(e)
            emb = torch.tensor(np.stack([np.zeros_like(v), v])[:, None, :], dtype=torch.float16, device=dev)
            kw = dict(image=base_img, strength=STRENGTH) if STRENGTH > 0 else {}
            img = pipe(prompt=b["prompt"], negative_prompt=neg, ip_adapter_image_embeds=[emb],
                       num_inference_steps=STEPS, guidance_scale=5.0,
                       generator=torch.Generator(dev).manual_seed(SEED), **kw).images[0]
            img.save(f"{out_dir}/{b['name']}_{f}_{k:.0f}.png")
        print(b["name"], f, "done", flush=True)
print("ok")
