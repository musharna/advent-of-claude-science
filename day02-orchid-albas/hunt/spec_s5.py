"""STEP 5 selection + chooser spec + a plain contact sheet for my sealed read (pre-registered: grill_hidden_forms_2026-11-08.md STEP 5)."""
import json, sys
from pathlib import Path
O = Path("/home/mjarnold/collect/alba_2026-11/out"); d = json.load(open(O / "step4/step4_result.json"))
src = lambda p: Path(p).name.split("_")[0] if "_" in Path(p).name else "other"
reviewed = {e["binomial"] for e in d["best_per_species"][:40]}
typ = {e["binomial"]: e["typ_path"] for e in d["best_per_species"]}
best = {}
for c in d["candidates"]:
    if src(c["path"]) in ("powo", "treeoflife") or c["binomial"] in reviewed: continue
    k = (c["anth"], -c["wpct"])
    if c["binomial"] not in best or k < (best[c["binomial"]]["anth"], -best[c["binomial"]]["wpct"]): best[c["binomial"]] = c
order = sorted(best.values(), key=lambda c: (-(c["median"] - c["anth"]), -c["wpct"]))
dropped = sum(src(c["path"]) in ("powo", "treeoflife") for c in d["candidates"])
print(f"candidates {len(d['candidates'])}, dropped powo/treeoflife {dropped}, species eligible {len(order)} (excl. 40 reviewed)")
sel = order[:40]
if len(sel) < 40: sys.exit("FAIL: fewer than 40 eligible species")
spec = {"title": "Hidden color forms: next 40 (filtered)", "tag": "forms-40b",
 "intro": "<p>The next 40 candidates, one per species, from species not in the first round. Same question: <b>left</b> = a typical photo of the species, <b>right</b> = the flagged photo. Is the right-hand photo a <b>real</b> color form of that species (white, yellow or green, without the usual pigment), a <b>wrong species</b>, <b>junk</b> (herbarium, drawing, no flower, something else measured), or are you <b>unsure</b>?</p>",
 "choices": [["R", "Real form", "#27ae60"], ["W", "Wrong species", "#2c7fb8"], ["J", "Junk", "#c0392b"], ["U", "Unsure", "#7f8c8d"]],
 "items": [{"title": f"<i>{c['binomial']}</i>", "left": typ[c["binomial"]], "right": c["path"],
            "info": f"typical pigment share {c['median']:.2f} · flagged {c['anth']:.2f} · source {src(c['path'])} · flower cut-out {c['area']*100:.1f}% of frame"} for c in sel]}
json.dump(spec, open(O / "review_40b_spec.json", "w")); json.dump(sel, open(O / "step5_selection.json", "w"), indent=1)
from PIL import Image, ImageDraw
H = 340; sheet = Image.new("RGB", (1220, 20 * H), "white"); dr = ImageDraw.Draw(sheet)
def tile(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((300, 300)); return im
for i, c in enumerate(sel):
    x0, y0 = (i % 2) * 610, (i // 2) * H
    sheet.paste(tile(typ[c["binomial"]]), (x0, y0)); sheet.paste(tile(c["path"]), (x0 + 305, y0))
    dr.text((x0 + 4, y0 + 304), f"#{i+1} {c['binomial']} | typ {c['median']:.2f}", fill="black")
    dr.text((x0 + 4, y0 + 320), f"cand {c['anth']:.2f} | area {c['area']:.3f} | {src(c['path'])}", fill="black")
sheet.save(O / "step5_sheet.jpg", quality=80)
from collections import Counter; print("sources", Counter(src(c["path"]) for c in sel))
