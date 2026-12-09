"""BioCLIP 2 image embeddings on the CPU (fp32, eval preprocess, L2-normalized), saved every 20 batches and resumed.
plantcad2 env. Run from day09-white-names: python -s scripts/05_embed.py data/manifest_e.json (then data/manifest_f.json) -> data/emb_ef.npz"""
import json, os, signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(4 * 3600)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, open_clip, torch
from PIL import Image
torch.set_num_threads(8)
man = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/manifest_e.json"))
ids = sorted({x["photo_id"] for x in man})
P = "data/emb_ef.npz"
done = dict(zip(*[np.load(P)[k] for k in ("photo_id", "emb")])) if os.path.exists(P) else {}
done = {int(k): v for k, v in done.items()}
model, _, pre = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2")
model.eval()
todo, bad = [i for i in ids if i not in done], []
for b in range(0, len(todo), 32):
    xs, ok = [], []
    for i in todo[b:b + 32]:
        try:
            xs.append(pre(Image.open(f"images/{i}.jpg").convert("RGB"))); ok.append(i)
        except Exception as e:
            bad.append((i, repr(e)[:80]))
    if xs:
        with torch.no_grad():
            f = torch.nn.functional.normalize(model.encode_image(torch.stack(xs)).float(), dim=-1).numpy()
        done.update(zip(ok, f))
    if (b // 32) % 20 == 19 or b + 32 >= len(todo):
        k = sorted(done)
        np.savez(P, photo_id=np.array(k), emb=np.stack([done[i] for i in k]))
        print(len(done), "of", len(ids), flush=True)
print(len(done), "embedded;", len(bad), "unreadable", bad[:5])
if len(bad) > 0.02 * len(ids):
    sys.exit("FAIL: >2% unreadable")
