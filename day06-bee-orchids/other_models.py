# Other models: OWLv2 and Grounding DINO best "an insect" score per photo (first-set insect photos, to set
# the threshold, and every held-out photo), and Qwen2.5-VL-3B yes/no to "Is there an insect in this photo?".
# Output: other_scores.csv (file, set, group, taxon, owl, gdino, qwen). Usage (CUDA GPU): python other_models.py
import csv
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

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)
rows = [
    dict(r, set="first")
    for r in csv.DictReader(open("photos.csv"))
    if r["group"] == "insect"
]
rows += [dict(r, set="heldout") for r in csv.DictReader(open("heldout.csv"))]
ims = lambda: ((r, Image.open(r["file"]).convert("RGB")) for r in rows)
out = {
    r["file"]: dict(file=r["file"], set=r["set"], group=r["group"], taxon=r["taxon"])
    for r in rows
}

op = Owlv2Processor.from_pretrained("google/owlv2-base-patch16-ensemble")
om = (
    Owlv2ForObjectDetection.from_pretrained("google/owlv2-base-patch16-ensemble")
    .cuda()
    .eval()
)
with torch.no_grad():
    for r, im in ims():
        x = op(
            text=[["an insect"]],
            images=gray_square(im),
            do_rescale=False,
            return_tensors="pt",
        ).to("cuda")
        out[r["file"]]["owl"] = round(float(om(**x).logits.sigmoid().max()), 4)
del om
torch.cuda.empty_cache()
print("owl done", flush=True)

gid = "IDEA-Research/grounding-dino-base"
gp = AutoProcessor.from_pretrained(gid)
gm = AutoModelForZeroShotObjectDetection.from_pretrained(gid).cuda().eval()
check_box_head(gm, gid)
with torch.no_grad():
    for r, im in ims():
        x = gp(images=im, text="an insect.", return_tensors="pt").to("cuda")
        n = int(x["attention_mask"].sum())
        out[r["file"]]["gdino"] = round(
            float(gm(**x).logits.sigmoid()[0, :, 1 : n - 1].max()), 4
        )
del gm
torch.cuda.empty_cache()
print("gdino done", flush=True)

qid = "Qwen/Qwen2.5-VL-3B-Instruct"
qp = AutoProcessor.from_pretrained(qid)
qm = (
    Qwen2_5_VLForConditionalGeneration.from_pretrained(qid, torch_dtype=torch.bfloat16)
    .cuda()
    .eval()
)
Q = [
    {
        "role": "user",
        "content": [
            {"type": "image"},
            {
                "type": "text",
                "text": "Is there an insect in this photo? Answer yes or no.",
            },
        ],
    }
]
prompt = qp.apply_chat_template(Q, add_generation_prompt=True)
with torch.no_grad():
    for r, im in ims():
        if r["set"] != "heldout":
            continue
        im.thumbnail((768, 768))
        x = qp(text=[prompt], images=[im], return_tensors="pt").to("cuda")
        g = qm.generate(**x, max_new_tokens=4, do_sample=False)
        a = (
            qp.batch_decode(g[:, x["input_ids"].shape[1] :], skip_special_tokens=True)[
                0
            ]
            .strip()
            .lower()
        )
        out[r["file"]]["qwen"] = a
print("qwen done", flush=True)
with open("other_scores.csv", "w", newline="") as fh:
    w = csv.DictWriter(
        fh, fieldnames=["file", "set", "group", "taxon", "owl", "gdino", "qwen"]
    )
    w.writeheader()
    w.writerows(out.values())
print("DONE", len(out), flush=True)
