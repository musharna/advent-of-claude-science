"""(6) Label spot-check: local contact sheets (/tmp only, deleted after viewing; photos are all-rights-reserved)
of 15 random coerulea plants and 15 random light plants (seeded), one photo each, plus key file."""
import signal, sys, random
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
rng = random.Random(20261219)
for cls, sel in (("coerulea", lambda p: p["rec"] == "coerulea"), ("light", lambda p: p["rec"] != "coerulea")):
    ps = rng.sample([p for p in PL if sel(p)], 15)
    sheet = Image.new("RGB", (5 * 240, 3 * 260), "white"); d = ImageDraw.Draw(sheet)
    for k, p in enumerate(ps):
        im = Image.open("/mnt/c/advent-bulk/color-forms/aos/" + P[p["rows"][0]]["id"].split("/")[-1] + ".jpg").convert("RGB"); im.thumbnail((236, 236))
        x, y = (k % 5) * 240, (k // 5) * 260; sheet.paste(im, (x + 2, y + 2)); d.text((x + 4, y + 240), f"{k} {p['species'][:16]}", fill="black")
        print(cls, k, p["species"], p["plant"], p["rec"])
    sheet.save(f"/tmp/oc_audit_sheet_{cls}.jpg", quality=85)
