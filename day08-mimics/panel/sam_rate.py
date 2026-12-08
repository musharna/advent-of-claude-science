# SAM 3 with each photo's target word (panel.py; threshold 0.5) on every photo; hit count and best score per photo.
# Usage (CUDA GPU): python sam_rate.py photos.csv sam.csv
import csv
import signal
import sys

from PIL import Image

from _sam3 import find, load
from panel import PANEL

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
    res = dict(file=r["file"], mimic=r["mimic"], role=r["role"], taxon=r["taxon"])
    _, sc, _ = find(sam, proc, im, PANEL[r["mimic"]]["word"], 0.5)
    res["n_sam"] = len(sc)
    res["s_sam"] = round(float(sc.max()), 3) if len(sc) else 0.0
    out.append(res)
    if k % 200 == 0:
        print(k, flush=True)
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print("DONE", len(out), flush=True)
