# PREREG.md models a and c, plus the butterfly box for b: SAM 3 "butterfly" and "butterfly head" best instances,
# Qwen2.5-VL-3B left/right first-word odds. Input photos.csv. Output fh_a.csv. Usage (CUDA, assetgen env): python -s fh_sam_qwen.py
import csv, importlib.util, signal, sys
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
spec = importlib.util.spec_from_file_location("sam3", "/home/mjarnold/.claude/skills/asset-gen/bin/_sam3.py")
S3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(S3)
model, proc = S3.load()
qid = "Qwen/Qwen2.5-VL-3B-Instruct"
qp = AutoProcessor.from_pretrained(qid)
qm = Qwen2_5_VLForConditionalGeneration.from_pretrained(qid, torch_dtype=torch.bfloat16).cuda().eval()
tok = qp.tokenizer
ids = lambda ws: sorted({tok.encode(w, add_special_tokens=False)[0] for w in ws})
LEFT, RIGHT = ids(["left", "Left", " left", " Left", "LEFT"]), ids(["right", "Right", " right", " Right", "RIGHT"])
Q = "Which side of the image is the butterfly's head on? Answer left or right."
rows = []
for k, r in enumerate(csv.DictReader(open("photos.csv"))):
    im = Image.open(r["file"]).convert("RGB"); im.thumbnail((1024, 1024)); W = im.width
    out = dict(file=r["file"], role=r["role"], taxon=r["taxon"], width=W)
    _, sc, bx = S3.find(model, proc, im, "butterfly", 0.05)
    b = bx[sc.argmax()] if len(sc) else [0, 0, W, im.height]
    out.update(bx0=float(b[0]), by0=float(b[1]), bx1=float(b[2]), by1=float(b[3]), b_score=float(sc.max()) if len(sc) else 0.0)
    _, sh, hb = S3.find(model, proc, im, "butterfly head", 0.05)
    cx = (b[0] + b[2]) / 2
    out.update(h_score=float(sh.max()) if len(sh) else 0.0,
               sam_call=("left" if (hb[sh.argmax()][0] + hb[sh.argmax()][2]) / 2 < cx else "right") if len(sh) else "")
    qi = im.copy(); qi.thumbnail((768, 768))
    msg = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": Q}]}]
    x = qp(text=[qp.apply_chat_template(msg, add_generation_prompt=True)], images=[qi], return_tensors="pt").to("cuda")
    with torch.no_grad():
        p = torch.softmax(qm(**x).logits[0, -1].float(), -1)
    pl, pr = p[LEFT].sum().item(), p[RIGHT].sum().item()
    out.update(q_left=pl / (pl + pr), q_mass=pl + pr, qwen_call="left" if pl > pr else "right")
    rows.append(out)
    if k % 50 == 0:
        print(k, out, flush=True)
with open("fh_a.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows))
