"""Tally the prioritized review + build the confirmed-forms list from all three review rounds (forms-40, forms-40b, forms-prio)."""
import json, csv, re, sys, collections
from pathlib import Path
O = Path("/home/mjarnold/collect/alba_2026-11/out")
raw = open(sys.argv[1]).read().split(":", 1)[1]
toks = [t.strip() for t in raw.split(" · ")]
ans = {}
for t in toks:
    m = re.match(r"(\d+) (\S)(?: \((.*)\))?$", t)
    if not m: sys.exit(f"FAIL parse: {t!r}")
    ans[int(m.group(1))] = (m.group(2), m.group(3) or "")
order = json.load(open(O / "review_prio_order.json"))
if len(ans) != len(order): sys.exit(f"FAIL: {len(ans)} answers vs {len(order)} cards")
c = collections.Counter(a for a, _ in ans.values()); print("forms-prio:", dict(c))
for lo in range(0, 170, 20):
    seg = [ans[i][0] for i in range(lo + 1, min(lo + 21, 170) + 1) if i <= 169]
    if seg: print(f"  cards {lo+1:3d}-{lo+len(seg):3d}: R {seg.count('R'):2d} J {seg.count('J'):2d} U {seg.count('U'):2d}  mean score {sum(order[i-1]['p'] for i in range(lo+1, lo+len(seg)+1))/len(seg):.2f}")
rows = {r["file"]: r for r in csv.DictReader(open(O / "hidden_forms_candidates.csv"))}
d = json.load(open(O / "step4/step4_result.json"))
r1 = "1 R · 2 J · 3 R · 4 R · 5 J · 6 J · 7 J · 8 J · 9 R · 10 J · 11 R · 12 R · 13 J · 14 J · 15 R · 16 R · 17 R · 18 J · 19 R · 20 J · 21 R · 22 J · 23 R · 24 R · 25 R · 26 U · 27 R · 28 U · 29 R · 30 R · 31 U · 32 J · 33 J · 34 R · 35 U · 36 R · 37 R · 38 J · 39 J · 40 J"
r2 = "1 U · 2 R · 3 J · 4 R · 5 R · 6 J · 7 R · 8 J · 9 R · 10 R · 11 R · 12 R · 13 R · 14 R · 15 J · 16 R · 17 J · 18 J · 19 ? · 20 R · 21 J · 22 R · 23 R · 24 R · 25 R · 26 J · 27 R · 28 R · 29 R · 30 R · 31 R · 32 R · 33 R · 34 J · 35 J · 36 R · 37 U · 38 R · 39 R · 40 U"
p = lambda s: {int(t.split()[0]): t.split()[1] for t in s.split(" · ")}
conf = []
for i, e in enumerate(d["best_per_species"][:40]):
    if p(r1)[i + 1] == "R": conf.append(("forms-40", e["binomial"], e["cand"]["path"]))
for i, cc in enumerate(json.load(open(O / "step5_selection.json"))):
    if p(r2)[i + 1] == "R": conf.append(("forms-40b", cc["binomial"], cc["path"]))
for i, o in enumerate(order):
    if ans[i + 1][0] == "R": conf.append(("forms-prio", o["binomial"], rows[o["file"]]["desktop_path"]))
fn = lambda p_: Path(p_).name
out = []
for rnd, b, path in conf:
    r = rows.get(fn(path), {})
    out.append({"binomial": b, "genus": b.split()[0], "review_round": rnd, "photo_pigment": r.get("photo_pigment", ""), "species_median_pigment": r.get("species_median_pigment", ""),
                "source": r.get("source", ""), "inat_link": r.get("inat_link", ""), "file": fn(path), "desktop_path": path})
out.sort(key=lambda r: r["binomial"])
assert len({r["binomial"] for r in out}) == len(out), "duplicate species across rounds"
with open(O / "confirmed_forms.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
g = collections.Counter(r["genus"] for r in out)
print(f"CONFIRMED: {len(out)} species with a real hidden color form ({collections.Counter(r['review_round'] for r in out)}), {len(g)} genera; top genera {g.most_common(8)}")
notes = {i: ans[i] for i in ans if ans[i][1]}; print("notes:", {i: (order[i-1]['binomial'], a, n) for i, (a, n) in notes.items()})
