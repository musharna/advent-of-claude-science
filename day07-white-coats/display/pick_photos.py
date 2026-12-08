"""Pick display photos (CC BY / CC0 only) by a fixed rule: per species, normals at quantiles .15/.5/.85 of the open
normals' centered w score, white forms at .2/.5/.8 of the open whites (off-project Y + project whites, no minor
leucism, squirrel: no observer-half-A photos, which built w); black squirrels at .2/.5/.8 of centered b. Each slot
lists 8 alternates in order of closeness; a slot moves to its next alternate only if the animal can't be seen.
Run from the albino-pilot dir with plantcad2 -> coat-direction/data/candidates.json + candidates.jpg"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "scripts")
from lib import observer_split

OPEN = ("cc-by", "cc0")
S = json.load(open("/home/mjarnold/advent-work/coat-direction/data/scores.json"))
w = np.load("data/w.npy")
man = json.load(open("data/manifest.json"))
Z = np.load("data/emb.npz"); ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
bi = [x for x in man if x["group"] == "build" and x["photo_id"] in ix]
A = observer_split(np.array([x["user_id"] for x in bi]))
halfA = {x["photo_id"] for x, a in zip(bi, A) if a}
SP = ["Sciurus carolinensis", "Turdus migratorius", "Buteo jamaicensis", "Passer domesticus", "Corvus brachyrhynchos"]
med = {s: np.median([r["w"] for r in S if r["species"] == s and r["set"] == "normal"]) for s in SP}
proj = []
for x in man:
    if (x["label"] == 1 and x["species"] in SP and x["license"] in OPEN and x["aberrant"] != "minor leucistic"
            and x["photo_id"] in ix and x["photo_id"] not in halfA):
        sw = float(Z["emb"][ix[x["photo_id"]]] @ w)
        proj.append(dict(x, set="white", source="project", w=sw, wc=sw - med[x["species"]]))
out = {}
def slots(pool, key, qs, tag):
    pool = sorted(pool, key=lambda r: r[key])
    for q in qs:
        t = q * (len(pool) - 1)
        alt = sorted(range(len(pool)), key=lambda i: abs(i - t))[:8]
        out[f"{tag}@{q}"] = [dict(pool[i], key=key) for i in alt]
for s in SP:
    sh = s.split()[0]
    slots([r for r in S if r["species"] == s and r["set"] == "normal" and r["license"] in OPEN], "wc", [.15, .5, .85], f"{sh}/normal")
    wp = [dict(r, source="offproject") for r in S if r["species"] == s and r["set"] == "white" and r["license"] in OPEN]
    wp += [r for r in proj if r["species"] == s]
    slots(wp, "wc", [.2, .5, .8], f"{sh}/white")
slots([r for r in S if r["set"] == "melanistic" and r["license"] in OPEN], "bc", [.2, .5, .8], "Sciurus/black")
json.dump(out, open("/home/mjarnold/advent-work/coat-direction/data/candidates.json", "w"), indent=0)
T = 220; font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
sheet = Image.new("RGB", (8 * T + 200, len(out) * T), "white"); d = ImageDraw.Draw(sheet)
for r_i, (k, alts) in enumerate(out.items()):
    d.text((5, r_i * T + 90), k, fill="black", font=font)
    for a_i, x in enumerate(alts):
        im = Image.open(f"images/{x['photo_id']}.jpg" if x.get("source") == "project" or x["set"] == "normal" else f"images_b/{x['photo_id']}.jpg").convert("RGB")
        im.thumbnail((T - 6, T - 6)); sheet.paste(im, (200 + a_i * T, r_i * T + 3))
        d.text((200 + a_i * T + 4, r_i * T + 4), str(a_i + 1), fill="yellow", font=font)
sheet.save("/home/mjarnold/advent-work/coat-direction/candidates.jpg", quality=80)
print(len(out), "slots", {k: len(v) for k, v in out.items()})
