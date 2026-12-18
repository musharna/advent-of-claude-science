# RISE saliency (random masks) for the video heat maps: CLIP ViT-L/14 on the clearwing hero (wasp vs moth),
# BioCLIP 2 on the coral-mimic hero (coral snake vs harmless snake). 2 x 3000 masks (8x8 grid, p=0.5, random shift,
# upsampled), hidden parts gray; map = mean pair margin when a pixel is visible minus overall mean. Two halves
# give a stability check (correlation). Output: rise.npz. Usage (CUDA): python rise.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import signal, sys
import numpy as np, pandas as pd, torch, torch.nn.functional as Fn, open_clip
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(2400)
dev = "cuda"
D = os.path.join(HERE, "..", "..", "panel")
X = pd.read_csv(f"{D}/examples.csv").set_index(["mimic", "role"])
JOBS = [("clip_l14", "ViT-L-14-quickgelu", "openai", "clearwing", ("a wasp", "a moth")),
        ("bioclip2", "hf-hub:imageomics/bioclip-2", None, "coral_mimic", ("a coral snake", "a harmless snake"))]
A = os.path.join(HERE, "..", "..", "panel", "anim") + "/"


def crop224(f):
    im = Image.open(f"{D}/" + f).convert("RGB"); w, h = im.size; c = min(w, h)
    return im.crop(((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c)).resize((224, 224), Image.BICUBIC)


def masks(n, g=8, p=0.5, s=224, seed=0):
    r = torch.Generator().manual_seed(seed)
    cell = int(np.ceil(s / g)); up = (g + 1) * cell
    grid = (torch.rand(n, 1, g, g, generator=r) < p).float()
    big = Fn.interpolate(grid, size=(up, up), mode="bilinear", align_corners=False)
    dx = torch.randint(0, cell, (n,), generator=r); dy = torch.randint(0, cell, (n,), generator=r)
    return torch.stack([big[i, :, dy[i]:dy[i] + s, dx[i]:dx[i] + s] for i in range(n)])


res = {}
for tag, name, pre, k, pair in JOBS:
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre)
    model = model.to(dev).eval(); tok = open_clip.get_tokenizer(name); norm = tf.transforms[-1]
    with torch.no_grad():
        t = model.encode_text(tok([f"a photo of {p}" for p in pair]).to(dev)).float(); t /= t.norm(dim=-1, keepdim=True)
    scale = model.logit_scale.exp().item()
    x = torch.from_numpy(np.asarray(crop224(X.file[k, "mimic"]))).permute(2, 0, 1).float()[None] / 255
    halves = []
    for seed in (1, 2):
        M = masks(3000, seed=seed); sc = []
        with torch.no_grad():
            for i in range(0, len(M), 100):
                m = M[i:i + 100]; b = x * m + 0.5 * (1 - m)
                e = model.encode_image(norm(b).to(dev)).float(); e /= e.norm(dim=-1, keepdim=True)
                s = (e @ t.T).cpu(); sc.append(scale * (s[:, 0] - s[:, 1]))
        sc = torch.cat(sc)
        sal = (M[:, 0] * sc[:, None, None]).sum(0) / M[:, 0].sum(0) - sc.mean()
        halves.append(sal.numpy())
    r = np.corrcoef(halves[0].ravel(), halves[1].ravel())[0, 1]
    sal = np.mean(halves, 0); res[f"rise_{tag}_{k}"] = sal; res[f"r_{tag}_{k}"] = r
    m = np.load(A + f"hero_{k}.npz")["mask"]
    m = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((224, 224))) > 127
    print(tag, k, f"half-vs-half r={r:.3f}  animal {sal[m].mean():+.3f}  background {sal[~m].mean():+.3f}", flush=True)
np.savez(os.path.join(HERE, "rise.npz"), **res)
