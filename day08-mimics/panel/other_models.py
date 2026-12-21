# Other models: OWLv2 and Grounding DINO best "a <word>" box score, and Qwen2.5-VL-3B yes/no to
# "Is there a <word> in this photo?", <word> = the photo's target word in panel.py, on every photo in photos.csv.
# Each model's scores are saved to other_<model>.csv as it finishes, and a model with a file is skipped on rerun.
# Output: other_scores.csv (file, mimic, role, taxon, owl, gdino, qwen). Usage (CUDA GPU): python other_models.py
import csv
import os
import signal
import sys

import torch
from PIL import Image
from _detectors import check_box_head, gray_square
from transformers import (
    AutoModelForZeroShotObjectDetection,
    AutoProcessor,
    Owlv2ForObjectDetection,
    Owlv2Processor,
    Qwen2_5_VLForConditionalGeneration,
)

from panel import PANEL, a

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(4 * 3600)
rows = list(csv.DictReader(open("photos.csv")))
word = lambda r: a(PANEL[r["mimic"]]["word"])  # with its article
ims = lambda: ((r, Image.open(r["file"]).convert("RGB")) for r in rows)


def owl():
    op = Owlv2Processor.from_pretrained("google/owlv2-base-patch16-ensemble")
    om = (
        Owlv2ForObjectDetection.from_pretrained("google/owlv2-base-patch16-ensemble")
        .cuda()
        .eval()
    )
    for r, im in ims():
        x = op(
            text=[[word(r)]],
            images=gray_square(im),
            do_rescale=False,
            return_tensors="pt",
        ).to("cuda")
        yield r["file"], round(float(om(**x).logits.sigmoid().max()), 4)


def gdino():
    gid = "IDEA-Research/grounding-dino-base"
    gp = AutoProcessor.from_pretrained(gid)
    gm = AutoModelForZeroShotObjectDetection.from_pretrained(gid).cuda().eval()
    check_box_head(gm, gid)
    for r, im in ims():
        x = gp(images=im, text=word(r) + ".", return_tensors="pt").to("cuda")
        n = int(x["attention_mask"].sum())
        yield (
            r["file"],
            round(float(gm(**x).logits.sigmoid()[0, :, 1 : n - 1].max()), 4),
        )


def qwen():
    qid = "Qwen/Qwen2.5-VL-3B-Instruct"
    qp = AutoProcessor.from_pretrained(qid)
    qm = (
        Qwen2_5_VLForConditionalGeneration.from_pretrained(
            qid, torch_dtype=torch.bfloat16
        )
        .cuda()
        .eval()
    )
    for r, im in ims():
        q = f"Is there {word(r)} in this photo? Answer yes or no."
        msg = [
            {
                "role": "user",
                "content": [{"type": "image"}, {"type": "text", "text": q}],
            }
        ]
        prompt = qp.apply_chat_template(msg, add_generation_prompt=True)
        im.thumbnail((768, 768))
        x = qp(text=[prompt], images=[im], return_tensors="pt").to("cuda")
        g = qm.generate(**x, max_new_tokens=4, do_sample=False)
        ans = qp.batch_decode(g[:, x["input_ids"].shape[1] :], skip_special_tokens=True)
        yield r["file"], ans[0].strip().lower()


cols = {}
for name, fn in (("owl", owl), ("gdino", gdino), ("qwen", qwen)):
    f = f"other_{name}.csv"
    if not os.path.exists(f):
        with torch.no_grad():
            res = list(fn())
        with open(f + ".tmp", "w", newline="") as fh:
            csv.writer(fh).writerows([("file", name)] + res)
        os.replace(f + ".tmp", f)
        torch.cuda.empty_cache()
    cols[name] = {r["file"]: r[name] for r in csv.DictReader(open(f))}
    assert len(cols[name]) == len(rows), (f, len(cols[name]), len(rows))
    print(name, "done", flush=True)
with open("other_scores.csv", "w", newline="") as fh:
    w = csv.DictWriter(
        fh, fieldnames=["file", "mimic", "role", "taxon", "owl", "gdino", "qwen"]
    )
    w.writeheader()
    for r in rows:
        w.writerow(
            dict(
                file=r["file"],
                mimic=r["mimic"],
                role=r["role"],
                taxon=r["taxon"],
                **{k: v[r["file"]] for k, v in cols.items()},
            )
        )
print("DONE", len(rows), flush=True)
