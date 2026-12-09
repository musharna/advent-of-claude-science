# Qwen2.5-VL-3B's first-token odds for the Day 8 question ("Is there a(n) <word> in this photo? Answer yes or no.",
# same image size as Day 8): P(yes) and P(no) summed over case and leading-space variants, renormalized.
# Output: qwen_prob.csv (file, word, p_yes, p_no, answer). Usage (assetgen env, CPU): python qwen_prob.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import csv, signal, sys
import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1800)
D = os.path.join(HERE, "..", "..", "panel") + "/"
ITEMS = [("photos/ant_spider/mimic/Myrmarachne/1998010_2430799.jpg", "an ant"),
         ("photos/clearwing/mimic/Pennisetia/186550905_326032346.jpg", "a wasp"),
         ("photos/coral_mimic/mimic/Lampropeltis_pyromelana/80171314_131373806.jpg", "a coral snake"),
         ("photos/owl_butterfly/mimic/Caligo/59124333_94448631.jpg", "an owl")]
qid = "Qwen/Qwen2.5-VL-3B-Instruct"
qp = AutoProcessor.from_pretrained(qid)
qm = Qwen2_5_VLForConditionalGeneration.from_pretrained(qid, torch_dtype=torch.bfloat16).eval()
tok = qp.tokenizer
ids = lambda words: sorted({tok.encode(w, add_special_tokens=False)[0] for w in words})
YES, NO = ids(["yes", "Yes", " yes", " Yes", "YES"]), ids(["no", "No", " no", " No", "NO"])
out = []
for f, w in ITEMS:
    im = Image.open(D + f).convert("RGB"); im.thumbnail((768, 768))
    msg = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": f"Is there {w} in this photo? Answer yes or no."}]}]
    x = qp(text=[qp.apply_chat_template(msg, add_generation_prompt=True)], images=[im], return_tensors="pt")
    with torch.no_grad():
        p = torch.softmax(qm(**x).logits[0, -1].float(), -1)
    py, pn = p[YES].sum().item(), p[NO].sum().item()
    out.append(dict(file=f, word=w, p_yes=py / (py + pn), p_no=pn / (py + pn), mass=py + pn, answer="yes" if py > pn else "no"))
    print(out[-1], flush=True)
with open(os.path.join(HERE, "qwen_prob.csv"), "w", newline="") as fh:
    wr = csv.DictWriter(fh, list(out[0])); wr.writeheader(); wr.writerows(out)
