"""Prioritized review: one candidate per unreviewed species (filtered set), picked + ordered by P(real) from a logistic fit on the user's
62 R/J verdicts (features: log cut-out area, white_frac, green_frac, model white rank; LOO AUC 0.93). Score not shown to the user."""
import json, csv
import numpy as np
from pathlib import Path
from sklearn.linear_model import LogisticRegression
O = Path("/home/mjarnold/collect/alba_2026-11/out")
M = json.load(open(O / "step4/step4_measures.json")); rows = list(csv.DictReader(open(O / "hidden_forms_candidates.csv")))
d = json.load(open(O / "step4/step4_result.json")); pid = {c["path"]: c["id"] for c in d["candidates"]}
typ = {e["binomial"]: e["typ_path"] for e in d["best_per_species"]}
def feats(r):
    m = M[pid[r["desktop_path"]]]
    return [np.log10(max(m["area_frac"], 1e-4)), m["white_frac"], m["green_frac"], float(r["model_white_rank_in_species"])]
lab = [r for r in rows if r["your_verdict"] in ("real form", "junk")]
clf = LogisticRegression(C=1.0, max_iter=1000).fit(np.array([feats(r) for r in lab]), np.array([r["your_verdict"] == "real form" for r in lab]))
reviewed = {e["binomial"] for e in d["best_per_species"][:40]} | {c["binomial"] for c in json.load(open(O / "step5_selection.json"))}
best = {}
for r in rows:
    if r["binomial"] in reviewed: continue
    pr = float(clf.predict_proba(np.array([feats(r)]))[0, 1])
    if r["binomial"] not in best or pr > best[r["binomial"]][0]: best[r["binomial"]] = (pr, r)
order = sorted(best.values(), key=lambda t: -t[0])
print("reviewed species excluded", len(reviewed), "| species to review", len(order), "| P(real) quartiles", np.percentile([p for p, _ in order], [75, 50, 25]).round(2).tolist(),
      "| expected real in top 50 / 100 / all", round(sum(p for p, _ in order[:50])), round(sum(p for p, _ in order[:100])), round(sum(p for p, _ in order)))
spec = {"title": f"Hidden color forms: {len(order)} species, most likely first", "tag": "forms-prio",
 "intro": f"<p>One photo per species you haven't reviewed yet ({len(order)} species), the most promising first — ordered by a score learned from your earlier calls, so real forms cluster near the top and it turns to junk further down. Stop whenever it stops being worth it. <b>Left</b> = typical photo of the species, <b>right</b> = the candidate. Is the right-hand photo a <b>real</b> color form of that species (white, yellow or green, without the usual pigment), a <b>wrong species</b>, <b>junk</b>, or are you <b>unsure</b>?</p>",
 "choices": [["R", "Real form", "#27ae60"], ["W", "Wrong species", "#2c7fb8"], ["J", "Junk", "#c0392b"], ["U", "Unsure", "#7f8c8d"]],
 "items": [{"title": f"<i>{r['binomial']}</i>", "left": typ[r["binomial"]], "right": r["desktop_path"],
            "info": f"typical pigment share {float(r['species_median_pigment']):.2f} · candidate {float(r['photo_pigment']):.2f} · source {r['source']}" + (f" · <a href='{r['inat_link']}' target='_blank'>iNat</a>" if r["inat_link"] else "")} for _, r in order]}
json.dump(spec, open(O / "review_prio_spec.json", "w")); json.dump([{"p": p, "binomial": r["binomial"], "file": r["file"]} for p, r in order], open(O / "review_prio_order.json", "w"), indent=1)
