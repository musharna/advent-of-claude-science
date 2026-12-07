# SAM 3 "insect" and "bee" (threshold 0.5) on every photo in a CSV; one row per photo with hit counts and best score.
# Usage (CUDA GPU): python sam_rate.py heldout.csv heldout_sam.csv
import csv
import signal
import sys

from PIL import Image

from _sam3 import find, load

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(5400)
sam, proc = load()
rows = list(csv.DictReader(open(sys.argv[1])))
out = []
for k, r in enumerate(rows):
    im = Image.open(r["file"]).convert("RGB")
    res = dict(file=r["file"], group=r["group"], taxon=r["taxon"])
    for prompt in ("insect", "bee"):
        _, s, _ = find(sam, proc, im, prompt, 0.5)
        res[f"n_{prompt}"] = len(s)
        res[f"s_{prompt}"] = round(float(s.max()), 3) if len(s) else 0.0
    out.append(res)
    if k % 200 == 0:
        print(k, flush=True)
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print("DONE", len(out), flush=True)
