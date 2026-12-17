# Blind label re-check: contact sheets of the 30 SAM-wrong photos cropped to the SAM butterfly box (+15% margin),
# numbered, no label or call shown. Key in sheet_key.csv (not to be read until the calls are written).
import signal, sys; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
import csv
from PIL import Image, ImageDraw
P = "/home/mjarnold/advent-of-claude-science/day15-disguises/panel5/"; WD = "/home/mjarnold/advent-work/mimics/panel5/"
A = {r["file"]: r for r in csv.DictReader(open(P + "fh_a.csv"))}
rows = list(csv.DictReader(open("wrong.csv")))
S, C = 360, 4
for s0 in range(0, len(rows), 12):
    chunk = rows[s0:s0 + 12]; sheet = Image.new("RGB", (S * C, S * ((len(chunk) + C - 1) // C)), "white")
    for k, r in enumerate(chunk):
        a = A[r["file"]]; im = Image.open(WD + r["file"]).convert("RGB"); im.thumbnail((1024, 1024))
        x0, y0, x1, y1 = (float(a[c]) for c in ("bx0", "by0", "bx1", "by1")); mx, my = 0.15 * (x1 - x0), 0.15 * (y1 - y0)
        cr = im.crop((max(0, x0 - mx), max(0, y0 - my), min(im.width, x1 + mx), min(im.height, y1 + my))); cr.thumbnail((S - 6, S - 6))
        sheet.paste(cr, ((k % C) * S + 3, (k // C) * S + 3))
        ImageDraw.Draw(sheet).rectangle([(k % C) * S, (k // C) * S, (k % C) * S + 34, (k // C) * S + 22], fill="yellow")
        ImageDraw.Draw(sheet).text(((k % C) * S + 4, (k // C) * S + 4), str(s0 + k), fill="black")
    sheet.save(f"sheet_{s0 // 12}.jpg", quality=85)
with open("sheet_key.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["n", "file", "role", "taxon", "l1", "sam_call"])
    for n, r in enumerate(rows): w.writerow([n, r["file"], r["role"], r["taxon"], r["l1"], r["sam_call"]])
