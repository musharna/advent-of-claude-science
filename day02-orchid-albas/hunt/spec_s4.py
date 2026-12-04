import json
from pathlib import Path
d = json.load(open("/home/mjarnold/collect/alba_2026-11/out/step4/step4_result.json"))
src = lambda p: Path(p).name.split("_")[0] if "_" in Path(p).name else "other"
spec = {"title": "Hidden color forms: whole-gallery top 40", "tag": "forms-40",
 "intro": "<p>The search measured 38,594 photos and found photos with no pink/purple/red pigment in 328 normally pigmented species. These are the 40 strongest, one per species. Each pair: <b>left</b> = a typical photo of the species, <b>right</b> = the flagged photo. Is the right-hand photo a <b>real</b> color form of that species (white, yellow or green, without the usual pigment), a <b>wrong species</b> (mislabeled), <b>junk</b> (herbarium sheet, drawing, no flower, the score measured something else), or are you <b>unsure</b>?</p>",
 "choices": [["R", "Real form", "#27ae60"], ["W", "Wrong species", "#2c7fb8"], ["J", "Junk", "#c0392b"], ["U", "Unsure", "#7f8c8d"]],
 "items": [{"title": f"<i>{e['binomial']}</i>", "left": e["typ_path"], "right": e["cand"]["path"],
            "info": f"typical pigment share {e['median']:.2f} · flagged {e['cand']['anth']:.2f} · source {src(e['cand']['path'])} · flower cut-out {e['cand']['area']*100:.1f}% of frame"} for e in d["best_per_species"][:40]]}
json.dump(spec, open("/home/mjarnold/collect/alba_2026-11/out/review_40_spec.json", "w"))
