"""Day 2 audit, test 3: are the 118 confirmed 'albas' white? SAM-mask white/green shares from step4_measures + numbered contact sheet."""

import csv
import json
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(300)
from pathlib import Path

from PIL import Image, ImageDraw

O = Path("/home/mjarnold/collect/alba_2026-11/out")
M = json.load(open(O / "step4/step4_measures.json"))
pid = {
    c["path"]: c["id"]
    for c in json.load(open(O / "step4/step4_result.json"))["candidates"]
}
conf = sorted(
    csv.DictReader(open(O / "confirmed_forms.csv")), key=lambda r: r["binomial"]
)
out = []
for i, r in enumerate(conf, 1):
    m = M[pid[r["desktop_path"]]]
    out.append(
        (
            i,
            r["binomial"],
            round(m["white_frac"], 2),
            round(m["green_frac"], 2),
            r["desktop_path"],
        )
    )
wf = sorted(o[2] for o in out)
print(
    "white_frac of flower mask (s<0.20, v>0.55): quartiles",
    wf[len(wf) // 4],
    wf[len(wf) // 2],
    wf[3 * len(wf) // 4],
    "| <0.30:",
    sum(x < 0.30 for x in wf),
    "| green_frac>0.30:",
    sum(o[3] > 0.30 for o in out),
)
with open("t3_confirmed_measures.tsv", "w") as f:
    f.writelines("\t".join(map(str, o)) + "\n" for o in out)
T, C = 150, 10
for part in range(0, len(out), 60):
    chunk = out[part : part + 60]
    rows = (len(chunk) + C - 1) // C
    sh = Image.new("RGB", (C * T, rows * (T + 14)), "white")
    d = ImageDraw.Draw(sh)
    for k, (i, b, wfr, gfr, p) in enumerate(chunk):
        im = Image.open(p).convert("RGB")
        im.thumbnail((T, T))
        x, y = (k % C) * T, (k // C) * (T + 14)
        sh.paste(im, (x, y))
        d.text((x + 2, y + T), f"{i} w{wfr:.2f} g{gfr:.2f}", fill="black")
    sh.save(f"t3_sheet_{part // 60 + 1}.jpg", quality=80)
