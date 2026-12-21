# Post figure: each audited day's headline (days 1-17, Day 12 not audited), whether it holds after the audit,
# and what changed. Input: audit/scorecard.csv. Output: figures/audit.png. Usage: python fig_audit.py
import csv

from PIL import Image, ImageDraw, ImageFont

F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s)
INK, NOTE, BG, GRID = (34, 34, 34), (90, 90, 85), (250, 249, 246), (225, 223, 216)
WHITE = (255, 255, 255)
CHIP = {
    "holds": ((105, 103, 96), WHITE),
    "weaker": ((247, 196, 150), INK),
    "fails": ((214, 90, 10), WHITE),
}
FOOT = [
    "Days 6, 8, 15, 16: the models were never offered the mimic's own name. Also three setup bugs",
    "no AI reviewer caught: CLIP built with the wrong activation, OWLv2 given black instead of gray",
    "padding, Grounding DINO loaded with its box head untrained.",
]
rows = list(csv.DictReader(open("audit/scorecard.csv")))
n = {k: sum(r["status"] == k for r in rows) for k in CHIP}
W, top, step = 1800, 300, 128
H = top + step * len(rows) + 60 + 44 * len(FOOT)
im = Image.new("RGB", (W, H), BG)
dr = ImageDraw.Draw(im)
dr.text((70, 50), "Days 1-17, audited", font=F("SemiBold", 62), fill=INK)
dr.text(
    (70, 135),
    f"Does each day's headline hold? {n['holds']} hold, {n['weaker']} are weaker, {n['fails']} fail.",
    font=F("Regular", 38),
    fill=NOTE,
)
dr.text(
    (70, 190),
    "Day 12 was not audited. Under each headline: what changed.",
    font=F("Regular", 32),
    fill=NOTE,
)
for i, r in enumerate(rows):
    y = top + i * step
    dr.line([70, y - 24, W - 70, y - 24], fill=GRID, width=2)
    dr.text((70, y), f"Day {r['day']}", font=F("Regular", 34), fill=NOTE)
    dr.text((230, y - 6), r["headline"], font=F("SemiBold", 38), fill=INK)
    dr.text((230, y + 44), r["note"], font=F("Regular", 33), fill=NOTE)
    col, txt = CHIP[r["status"]]
    dr.rounded_rectangle([W - 240, y - 2, W - 70, y + 52], radius=27, fill=col)
    dr.text(
        (W - 155, y + 25), r["status"], font=F("SemiBold", 32), fill=txt, anchor="mm"
    )
y = top + step * len(rows) - 24
dr.line([70, y, W - 70, y], fill=GRID, width=2)
for k, line in enumerate(FOOT):
    dr.text((70, y + 34 + 44 * k), line, font=F("Regular", 32), fill=INK)
im.save("figures/audit.png")
print("wrote figures/audit.png", im.size)
