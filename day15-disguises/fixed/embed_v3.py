# Embeddings for the v3 fixes, both models (CLIP ViT-L/14, BioCLIP 2): rare-species shard 2 (retention, labels unused),
# shards 5-6 (test) and the 400 names in two templates; Limenitis photos and labels (expand/limenitis.py).
# Output: emb_v3_<model>.npz. Usage (CUDA): python embed_v3.py
import glob, signal, sys
import numpy as np, open_clip, pandas as pd, torch
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
R2 = pd.read_csv("rare/rare2.csv"); keep = R2[R2.shard == 2].file.tolist(); R3 = pd.read_csv("rare/rare3.csv")
M = pd.read_csv("rare/metadata.csv").drop_duplicates("sciName").sort_values("sciName")
tax = [" ".join(map(str, r[["kingdom", "phylum", "class", "order", "family", "genus", "species"]])) for _, r in M.iterrows()]
LIM = sorted(glob.glob("/home/mjarnold/advent-work/mimics/expand/media/photo/*/*.jpg"))
LAB = ["a pipevine swallowtail", "a monarch butterfly", "a white admiral", "a red-spotted purple", "a viceroy butterfly", "a butterfly"]
for tag, name, pre in (("clip_l14", "ViT-L-14-quickgelu", "openai"), ("bioclip2", "hf-hub:imageomics/bioclip-2", None)):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre); model = model.cuda().eval(); tok = open_clip.get_tokenizer(name)
    nz = lambda x: torch.nn.functional.normalize(x.float(), dim=-1).cpu().numpy()
    with torch.no_grad():
        img = lambda fs: np.concatenate([nz(model.encode_image(torch.stack([tf(Image.open(f).convert("RGB")) for f in fs[i:i + 64]]).cuda())) for i in range(0, len(fs), 64)])
        txt = lambda ps: np.concatenate([nz(model.encode_text(tok(ps[i:i + 256]).cuda())) for i in range(0, len(ps), 256)])
        np.savez(f"emb_v3_{tag}.npz", keep=img(keep), test=img(R3.file.tolist()), test_names=R3.sciName.values, names=M.sciName.values,
                 txt_sci=txt([f"a photo of {s}." for s in M.sciName]), txt_tax=txt([f"a photo of {t} with common name {c}." for t, c in zip(tax, M.common)]),
                 lim=img(LIM), lim_files=np.array(LIM), lim_txt=txt([f"a photo of {l}" for l in LAB]))
    print(tag, "done", flush=True)
