# BioCLIP 2 occlusion map on the coral snake mimic hero photo (as clip_probe.py did for CLIP): gray 40 px patch slid
# over the 224 px crop, drop in the "coral snake" vs "harmless snake" margin per spot; plus both models' pair
# probabilities for the hero photos. Output: under.npz. Usage (CPU): python bioclip_occ.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np, pandas as pd, torch, open_clip
from PIL import Image
torch.set_num_threads(10)
D = os.path.join(HERE, "..", "..", "panel")
X = pd.read_csv(f"{D}/examples.csv").set_index(["mimic", "role"])
PAIR = {"ant_spider": ("an ant", "a spider"), "clearwing": ("a wasp", "a moth"), "coral_mimic": ("a coral snake", "a harmless snake"),
        "owl_butterfly": ("an owl", "a butterfly")}
def crop224(f):
    im = Image.open(f"{D}/" + f).convert("RGB"); w, h = im.size; c = min(w, h)
    return im.crop(((w - c) // 2, (h - c) // 2, (w - c) // 2 + c, (h - c) // 2 + c)).resize((224, 224), Image.BICUBIC)
res = {}
for tag, name, pre in (("clip_l14", "ViT-L-14-quickgelu", "openai"), ("bioclip2", "hf-hub:imageomics/bioclip-2", None)):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre); model.eval(); tok = open_clip.get_tokenizer(name)
    norm = tf.transforms[-1]; to_t = lambda im: norm(torch.from_numpy(np.asarray(im, np.float32) / 255).permute(2, 0, 1))
    scale = model.logit_scale.exp().item(); res[f"scale_{tag}"] = scale
    @torch.no_grad()
    def margin(ims, k):
        t = model.encode_text(tok([f"a photo of {p}" for p in PAIR[k]])); t /= t.norm(dim=-1, keepdim=True)
        out = []
        for i in range(0, len(ims), 32):
            e = model.encode_image(torch.stack([to_t(x) for x in ims[i:i + 32]])); e /= e.norm(dim=-1, keepdim=True)
            out.append((e @ t.T).numpy())
        s = np.concatenate(out); return scale * (s[:, 0] - s[:, 1])
    for k in PAIR:
        m0 = margin([crop224(X.file[k, "mimic"])], k)[0]; res[f"p_{tag}_{k}"] = 1 / (1 + np.exp(-m0))
        print(tag, k, "p(word)", round(float(res[f"p_{tag}_{k}"]), 3), flush=True)
    if tag == "bioclip2":
        k = "coral_mimic"; im = crop224(X.file[k, "mimic"]); base = margin([im], k)[0]
        ps, st = 40, 12; pos = list(range(0, 224 - ps + 1, st)); ims = []
        for y in pos:
            for x in pos:
                a = np.asarray(im).copy(); a[y:y + ps, x:x + ps] = 128; ims.append(Image.fromarray(a))
        m = margin(ims, k).reshape(len(pos), len(pos))
        heat = np.zeros((224, 224)); cnt = np.zeros((224, 224))
        for i, y in enumerate(pos):
            for j, x in enumerate(pos):
                heat[y:y + ps, x:x + ps] += base - m[i, j]; cnt[y:y + ps, x:x + ps] += 1
        res["occ_bioclip2_coral_mimic"] = heat / np.maximum(cnt, 1)
np.savez(os.path.join(HERE, "under.npz"), **res)
