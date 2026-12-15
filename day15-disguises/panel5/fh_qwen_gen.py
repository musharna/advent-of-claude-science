# Unplanned Qwen rerun (PREREG.md addendum): free-text answer to the head-side question on each photo and its mirror.
# Input photos.csv. Output fh_qwen_gen.csv (file, role, taxon, ans, ans_m, qwen_call, qwen_call_m). Usage (CUDA, assetgen env).
import csv, re, signal, sys
import torch
from PIL import Image, ImageOps
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
qid = "Qwen/Qwen2.5-VL-3B-Instruct"
qp = AutoProcessor.from_pretrained(qid)
qm = Qwen2_5_VLForConditionalGeneration.from_pretrained(qid, torch_dtype=torch.bfloat16).cuda().eval()
Q = "Which side of the image is the butterfly's head on? Answer left or right."
def ask(im):
    msg = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": Q}]}]
    x = qp(text=[qp.apply_chat_template(msg, add_generation_prompt=True)], images=[im], return_tensors="pt").to("cuda")
    with torch.no_grad():
        y = qm.generate(**x, max_new_tokens=24, do_sample=False)
    return qp.batch_decode(y[:, x["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
def call(a):
    w = set(re.findall(r"\b(left|right)\b", a.lower()))
    return w.pop() if len(w) == 1 else ""
rows = []
for k, r in enumerate(csv.DictReader(open("photos.csv"))):
    im = Image.open(r["file"]).convert("RGB"); im.thumbnail((768, 768))
    a, am = ask(im), ask(ImageOps.mirror(im))
    rows.append(dict(file=r["file"], role=r["role"], taxon=r["taxon"], ans=a, ans_m=am, qwen_call=call(a), qwen_call_m=call(am)))
    if k % 40 == 0:
        print(k, rows[-1], flush=True)
with open("fh_qwen_gen.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows))
