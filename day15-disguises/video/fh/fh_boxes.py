# SAM 3 best "butterfly" and "butterfly head" boxes for the candidate example photos (same settings as panel5 fh_sam_qwen.py).
# Input cands.csv. Output boxes.csv. Usage (CUDA, assetgen env): python -s fh_boxes.py
import csv, importlib.util, signal, sys
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
spec = importlib.util.spec_from_file_location("sam3", "/home/mjarnold/.claude/skills/asset-gen/bin/_sam3.py")
S3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(S3)
model, proc = S3.load()
P5 = "/home/mjarnold/advent-work/mimics/panel5/"
rows = []
for r in csv.DictReader(open("cands.csv")):
    im = Image.open(P5 + r["file"]).convert("RGB"); im.thumbnail((1024, 1024))
    out = dict(file=r["file"], w=im.width, h=im.height)
    for key, prompt in (("b", "butterfly"), ("hd", "butterfly head")):
        _, sc, bx = S3.find(model, proc, im, prompt, 0.05)
        b = [float(v) for v in bx[sc.argmax()]] if len(sc) else [0, 0, 0, 0]
        out.update({f"{key}{k}": v for k, v in zip(("x0", "y0", "x1", "y1"), b)}, **{f"{key}_score": float(sc.max()) if len(sc) else 0.0})
    rows.append(out)
with open("boxes.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("DONE", len(rows))
