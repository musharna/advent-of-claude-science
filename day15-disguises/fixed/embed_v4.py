# Embeddings of rare-species shards 7-8 (v4 test set), both models. Output: emb_v4_<model>.npz. Usage (CUDA): python embed_v4.py
import signal, sys
import numpy as np, open_clip, pandas as pd, torch
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
R4 = pd.read_csv("rare/rare4.csv")
for tag, name, pre in (("clip_l14", "ViT-L-14-quickgelu", "openai"), ("bioclip2", "hf-hub:imageomics/bioclip-2", None)):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre); model = model.cuda().eval()
    nz = lambda x: torch.nn.functional.normalize(x.float(), dim=-1).cpu().numpy(); fs = R4.file.tolist()
    with torch.no_grad():
        e = np.concatenate([nz(model.encode_image(torch.stack([tf(Image.open(f).convert("RGB")) for f in fs[i:i + 64]]).cuda())) for i in range(0, len(fs), 64)])
    np.savez(f"emb_v4_{tag}.npz", test=e, test_names=R4.sciName.values); print(tag, "done", e.shape, flush=True)
