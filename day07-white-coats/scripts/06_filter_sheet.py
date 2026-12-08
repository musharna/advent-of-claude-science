"""Contact sheet of a random sample of white-form photos (label-filter check). Usage: python 06_filter_sheet.py MANIFEST IMG_DIR OUT.jpg"""
import json, sys, random, signal; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
from PIL import Image, ImageDraw
man = json.load(open(sys.argv[1])); rng = random.Random(5); T = 180
wh = [x for x in man if x["label"] == 1]; sp = sorted({x["species"] for x in wh})
pick = rng.sample([x for x in wh if x["group"] == "build"], 30)
for s in sp:
    if s != "Sciurus carolinensis": pick += rng.sample([x for x in wh if x["species"] == s], min(6, sum(x["species"] == s for x in wh)))
cols = 8; rows = (len(pick) + cols - 1) // cols; sheet = Image.new("RGB", (cols * T, rows * (T + 14)), "white"); d = ImageDraw.Draw(sheet)
for i, x in enumerate(pick):
    im = Image.open(f"{sys.argv[2]}/{x['photo_id']}.jpg").convert("RGB"); im.thumbnail((T, T)); X, Y = (i % cols) * T, (i // cols) * (T + 14)
    sheet.paste(im, (X, Y)); d.text((X + 2, Y + T), f"{x['species'].split()[1][:10]} {x['aberrant'][:9]} {x['obs_id']}", fill="black")
sheet.save(sys.argv[3], quality=85); print(len(pick), "tiles")
