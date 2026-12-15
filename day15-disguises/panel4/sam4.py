# PREREG.md parts 2-3: SAM 3 on every animal photo (disguised and relatives); crypsis systems prompted with the truth
# word, eyespot systems with "eye". Per photo: best score and count of instances >= 0.5.
# Output: sam4.csv (stats: sam4_stats.py). Usage (CUDA, assetgen env): python -s sam4.py
import csv
import importlib.util
import signal
import sys

from PIL import Image

from panel4 import PANEL4

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(5400)
spec = importlib.util.spec_from_file_location(
    "sam3", "/home/mjarnold/.claude/skills/asset-gen/bin/_sam3.py"
)
S3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S3)
model, proc = S3.load()
P = [r for r in csv.DictReader(open("photos.csv")) if r["role"] != "target"]
rows = []
for k, r in enumerate(P):
    p = PANEL4[r["system"]]
    prompt = p["truth"] if p["kind"] == "crypsis" else "eye"
    im = Image.open(r["file"]).convert("RGB")
    im.thumbnail((1024, 1024))
    _, sc, _ = S3.find(model, proc, im, prompt, 0.05)
    rows.append(
        dict(
            file=r["file"],
            system=r["system"],
            role=r["role"],
            taxon=r["taxon"],
            prompt=prompt,
            best=float(sc.max()) if len(sc) else 0.0,
            n05=int((sc >= 0.5).sum()),
        )
    )
    if k % 200 == 0:
        print(k, len(P), flush=True)
with open("sam4.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("SAM DONE", len(rows))
