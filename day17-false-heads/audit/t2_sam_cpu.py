# SAM 3 on CPU (fp32) for listed photos: reproduce sam_call (control), save butterfly + head box geometry, all head
# instances, and an overlay PNG (green = butterfly box, red = best head box, orange = other head boxes).
# Usage: python t2_sam_cpu.py LIST.csv OUT.csv OVERLAY_DIR   (LIST.csv has file column, relative to panel5 work dir)
import signal, sys; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(570)
import csv, os, time
os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from pathlib import Path
from PIL import Image, ImageDraw
from transformers import Sam3Model, Sam3Processor
torch.set_num_threads(8)
W = Path.home() / ".cache/asset-gen/weights/sam3"
model = Sam3Model.from_pretrained(W, dtype=torch.float32).eval(); proc = Sam3Processor.from_pretrained(W)
def find(im, text, thr=0.05):
    x = proc(images=im, text=text, return_tensors="pt")
    with torch.no_grad(): out = model(**x)
    r = proc.post_process_instance_segmentation(out, threshold=thr, mask_threshold=0.5, target_sizes=[im.size[::-1]])[0]
    return r["scores"].float().numpy(), r["boxes"].float().numpy()
WD = "/home/mjarnold/advent-work/mimics/panel5/"
lst, outp, od = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(od, exist_ok=True)
rows = []
for r in csv.DictReader(open(lst)):
    t0 = time.time()
    im = Image.open(WD + r["file"]).convert("RGB"); im.thumbnail((1024, 1024)); Wd = im.width
    sc, bx = find(im, "butterfly"); b = bx[sc.argmax()] if len(sc) else [0, 0, Wd, im.height]
    sh, hb = find(im, "butterfly head"); cx = (b[0] + b[2]) / 2
    o = dict(file=r["file"], role=r["role"], taxon=r["taxon"], l1=r["l1"], sam_call_pub=r["sam_call"],
             b_score=float(sc.max()) if len(sc) else 0.0, h_score=float(sh.max()) if len(sh) else 0.0, n_head=len(sh))
    if len(sh):
        h = hb[sh.argmax()]; hc = (h[0] + h[2]) / 2
        o.update(sam_call_cpu="left" if hc < cx else "right",
                 head_w_frac=(h[2] - h[0]) / max(b[2] - b[0], 1),           # head box width / butterfly box width
                 head_pos=(hc - b[0]) / max(b[2] - b[0], 1))                 # 0 = left edge of butterfly box, 1 = right
        d = ImageDraw.Draw(im)
        d.rectangle(list(map(float, b)), outline=(0, 255, 0), width=4)
        for s, hh in zip(sh, hb):
            d.rectangle(list(map(float, hh)), outline=(255, 0, 0) if s == sh.max() else (255, 160, 0), width=4 if s == sh.max() else 2)
    im.save(f"{od}/{r['taxon'].replace(' ', '_')}_{Path(r['file']).stem}.jpg", quality=80)
    rows.append(o); print(round(time.time() - t0, 1), o, flush=True)
with open(outp, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)); w.writeheader(); w.writerows(rows)
print("DONE", len(rows))
