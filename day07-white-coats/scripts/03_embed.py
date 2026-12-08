"""BioCLIP 2 image embeddings (open_clip hf-hub:imageomics/bioclip-2, eval preprocess, fp32 weights + autocast fp16, L2-normalized).
plantcad2 env (open_clip 3.3, torch 2.7.1+cu128). Usage: python -s 03_embed.py MANIFEST IMG_DIR OUT.npz"""
import json, os, sys, time, signal
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, torch, open_clip
from PIL import Image
man = json.load(open(sys.argv[1])); d = sys.argv[2]; t0 = time.time()
model, _, pre = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2"); model = model.cuda().eval()
print(f"loaded {time.time()-t0:.1f}s", flush=True)
ids, embs, bad = [], [], []
B = 64
for i in range(0, len(man), B):
    xs, ok = [], []
    for x in man[i:i + B]:
        try: xs.append(pre(Image.open(os.path.join(d, f"{x['photo_id']}.jpg")).convert("RGB"))); ok.append(x["photo_id"])
        except Exception as e: bad.append((x["photo_id"], repr(e)[:100]))
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
        f = model.encode_image(torch.stack(xs).cuda()).float()
    embs.append(torch.nn.functional.normalize(f, dim=-1).cpu().numpy()); ids += ok
E = np.concatenate(embs); assert np.isfinite(E).all() and len(E) == len(ids)
np.savez(sys.argv[3], photo_id=np.array(ids), emb=E)
print(f"{len(ids)} embedded, dim {E.shape[1]}, {len(bad)} unreadable {bad[:5]}, {time.time()-t0:.0f}s")
if len(bad) > 0.02 * len(man): sys.exit("FAIL: >2% unreadable")
