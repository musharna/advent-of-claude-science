"""(5b) Color vs non-color inside the embedding: OrchidCLIP fused embeddings (same towers/decode as ../../embed_gpu.py)
of the AOS test photos as-is (positive control vs emb_family.npz), grayscale, and Gaussian-blurred (radius 12 px at
384). Usage (plantcad2 env): python a6_embed_variants.py OUT.npz [limit]"""
import os, sys, signal, time, csv
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3 * 3600)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, torch
from PIL import Image, ImageFilter
torch.set_num_threads(int(os.environ.get("NT", "8")))
sys.path.insert(0, "/home/mjarnold/collect/deploy_v14/src")
from scripts.score_clip_versions import OpenCLIPEmbedder
DEV = os.environ.get("DEV", "cpu")
P = list(csv.DictReader(open("/home/mjarnold/advent-of-claude-science/day19-color-forms/round1/results/preds_real.csv")))
ids = [p["id"] for p in P][: int(sys.argv[2]) if len(sys.argv) > 2 else None]
def load(p):
    im = Image.open(p).convert("RGB")
    if max(im.size) > 384: im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    im.load(); return im
base = [load("/mnt/c/advent-bulk/color-forms/aos/" + i.split("/")[-1] + ".jpg") for i in ids]
V = {"orig": base, "gray": [im.convert("L").convert("RGB") for im in base],
     "blur": [im.filter(ImageFilter.GaussianBlur(12)) for im in base]}
def run(model, pre, ims):
    out = []
    with torch.no_grad():
        for b in range(0, len(ims), 16):
            x = torch.stack([pre(im) for im in ims[b:b + 16]]).to(DEV)
            out.append(torch.nn.functional.normalize(model.encode_image(x).float(), dim=-1).cpu().numpy())
    return np.concatenate(out)
res = {}
for tag, ck in (("v8", "/home/mjarnold/orchid_clip_v8/epoch_5"), ("v9", "/home/mjarnold/collect/covfix/wise05")):
    e = OpenCLIPEmbedder(ck, DEV)
    for v, ims in V.items():
        t0 = time.time(); res[(tag, v)] = run(e.model, e.preprocess, ims); print(tag, v, len(ims), f"{time.time()-t0:.0f}s", flush=True)
    del e
np.savez(sys.argv[1], id=np.array(ids), **{v: np.concatenate([res[("v8", v)], res[("v9", v)]], 1) / np.sqrt(2) for v in V})
print("DONE", len(ids), flush=True)
