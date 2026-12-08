"""SAM 3 text-prompted ("animal") focal mask -> whiteness = frac masked px with S<0.20 & V>0.55; also whole-image brightness.
Focal rule + HSV copied from ~/collect/alba_2026-11/meta/step4_color.py. assetgen env. Usage: python -s 04_mask_white.py MANIFEST IMG_DIR OUT.json QC_DIR"""
import json, os, sys, time, signal, random
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3 * 3600)
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
import numpy as np, torch
from PIL import Image
from transformers import Sam3Model, Sam3Processor
W = Path.home() / ".cache/asset-gen/weights/sam3"
man = json.load(open(sys.argv[1])); d = sys.argv[2]; out = sys.argv[3]; qc = Path(sys.argv[4]); qc.mkdir(parents=True, exist_ok=True)
def rgb2hsv(a):
    a = a.astype(np.float32) / 255; mx, mn = a.max(1), a.min(1); dd = mx - mn; s = np.where(mx > 0, dd / np.maximum(mx, 1e-6), 0)
    return s, mx
def whiteness(px): s, v = rgb2hsv(px); return float(((s < 0.20) & (v > 0.55)).mean())
# planted check (PREREG): white square -> 1.0, saturated red -> 0.0
assert whiteness(np.full((100, 3), 245, np.uint8)) == 1.0 and whiteness(np.tile(np.array([[220, 20, 20]], np.uint8), (100, 1))) == 0.0
t0 = time.time(); model = Sam3Model.from_pretrained(W, dtype=torch.bfloat16).to("cuda").eval(); proc = Sam3Processor.from_pretrained(W)
print(f"loaded {time.time()-t0:.1f}s", flush=True)
res = json.load(open(out)) if os.path.exists(out) else {}
qc_ids = set(x["photo_id"] for x in random.Random(1).sample(man, 60)); errs = []
for k, x in enumerate(man):
    pid = str(x["photo_id"])
    if pid in res: continue
    try: im = Image.open(os.path.join(d, f"{pid}.jpg")).convert("RGB")
    except Exception as e: errs.append((pid, repr(e)[:100])); res[pid] = {"err": repr(e)[:100]}; continue
    rec = {"brightness": float(np.asarray(im.convert("L"), np.float32).mean() / 255)}
    if max(im.size) > 1024: im.thumbnail((1024, 1024))
    inp = proc(images=im, text="animal", return_tensors="pt").to("cuda"); inp["pixel_values"] = inp["pixel_values"].to(torch.bfloat16)
    with torch.no_grad(): o = model(**inp)
    r = proc.post_process_instance_segmentation(o, threshold=0.5, mask_threshold=0.5, target_sizes=[im.size[::-1]])[0]
    rec["n_inst"] = int(len(r["masks"])); a = np.asarray(im); H, Wd = a.shape[:2]
    if len(r["masks"]):
        m = r["masks"].bool().cpu().numpy(); hd = np.hypot(H, Wd) / 2; best, bi = -1, -1
        for j, mm in enumerate(m):
            ys, xs = np.nonzero(mm)
            if not len(ys): continue
            sc = len(ys) / (H * Wd) * (1 - np.hypot(ys.mean() - H / 2, xs.mean() - Wd / 2) / hd)
            if sc > best: best, bi = sc, j
        if bi >= 0:
            mm = m[bi]; rec.update(area_frac=float(mm.mean()), mask_white=whiteness(a[mm]))
            if x["photo_id"] in qc_ids:
                ov = a.copy(); ov[~mm] = (ov[~mm] * 0.25).astype(np.uint8); Image.fromarray(ov).save(qc / f"{pid}_{x['label']}.jpg", quality=80)
    res[pid] = rec
    if k % 500 == 0: json.dump(res, open(out, "w")); print(f"{k} done {time.time()-t0:.0f}s", flush=True)
json.dump(res, open(out, "w"))
nm = sum("mask_white" in r for r in res.values())
print(f"{len(res)} measured, {nm} with mask, {len(errs)} errors, {time.time()-t0:.0f}s")
if len(errs) > 0.02 * len(man): sys.exit("FAIL: >2% errors")
