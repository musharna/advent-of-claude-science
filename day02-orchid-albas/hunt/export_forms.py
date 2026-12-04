"""Export the filtered hidden-form candidates (memory grill_hidden_forms_2026-11-08.md, after STEP 5): CSV + browsable HTML by species.
Filter = drop powo/treeoflife sources (validated STEP 5). User verdicts from the two 40-pair reviews joined by photo path."""
import json, csv, base64, io, html, re, sys
from pathlib import Path
from PIL import Image
O = Path("/home/mjarnold/collect/alba_2026-11/out"); d = json.load(open(O / "step4/step4_result.json"))
fname = lambda p: Path(p).name
import sqlite3
_db = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
_lp = {lp: so for so, lp in _db.execute("SELECT source, local_path FROM images WHERE local_path IS NOT NULL")}
def src(p):
    if "/inat_captive_staging/" in p: return "inat_captive"
    if "/blr_staging_panels/" in p: return "blr_panels"
    rel = p.split("/orchid-data/images/", 1)[-1]
    return _lp.get(rel, fname(p).split("_")[0] if "_" in fname(p) else "unknown")
r1 = "1 R · 2 J · 3 R · 4 R · 5 J · 6 J · 7 J · 8 J · 9 R · 10 J · 11 R · 12 R · 13 J · 14 J · 15 R · 16 R · 17 R · 18 J · 19 R · 20 J · 21 R · 22 J · 23 R · 24 R · 25 R · 26 U · 27 R · 28 U · 29 R · 30 R · 31 U · 32 J · 33 J · 34 R · 35 U · 36 R · 37 R · 38 J · 39 J · 40 J"
r2 = "1 U · 2 R · 3 J · 4 R · 5 R · 6 J · 7 R · 8 J · 9 R · 10 R · 11 R · 12 R · 13 R · 14 R · 15 J · 16 R · 17 J · 18 J · 19 ? · 20 R · 21 J · 22 R · 23 R · 24 R · 25 R · 26 J · 27 R · 28 R · 29 R · 30 R · 31 R · 32 R · 33 R · 34 J · 35 J · 36 R · 37 U · 38 R · 39 R · 40 U"
parse = lambda s: {int(t.split()[0]): t.split()[1] for t in s.split(" · ")}
name = {"R": "real form", "J": "junk", "U": "unsure", "W": "wrong species", "?": "unmarked"}
verdict = {}
for i, e in enumerate(d["best_per_species"][:40]): verdict[e["cand"]["path"]] = name[parse(r1)[i + 1]]
for i, c in enumerate(json.load(open(O / "step5_selection.json"))): verdict[c["path"]] = name[parse(r2)[i + 1]]
assert len(verdict) == 80, len(verdict)
typ = {e["binomial"]: e["typ_path"] for e in d["best_per_species"]}
pref = lambda p: fname(p).split("_")[0] if "_" in fname(p) else "other"
C = [c for c in d["candidates"] if pref(c["path"]) not in ("powo", "treeoflife") and src(c["path"]) not in ("powo", "treeoflife")]
by = {}
for c in C: by.setdefault(c["binomial"], []).append(c)
for v in by.values(): v.sort(key=lambda c: (c["anth"], -c["wpct"]))
order = sorted(by, key=lambda b: (-(by[b][0]["median"] - by[b][0]["anth"]), -by[b][0]["wpct"]))
def link(p):
    m = re.match(r"inaturalist_(\d+)_\d+", fname(p)) or (re.match(r"(\d+)_\d+", fname(p)) if "/inat_captive_staging/" in p else None)
    return f"https://www.inaturalist.org/observations/{m.group(1)}" if m else ""
rows = []
for sr, b in enumerate(order, 1):
    for c in by[b]:
        rows.append({"species_rank": sr, "binomial": b, "species_median_pigment": round(c["median"], 3), "photo_pigment": round(c["anth"], 3),
                     "model_white_rank_in_species": round(c["wpct"], 3), "flower_cutout_pct_of_frame": round(100 * c["area"], 2), "source": src(c["path"]),
                     "your_verdict": verdict.get(c["path"], ""), "inat_link": link(c["path"]), "file": fname(c["path"]), "desktop_path": c["path"]})
with open(O / "hidden_forms_candidates.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
reviewed_in = sum(1 for r in rows if r["your_verdict"])
print(f"CSV rows {len(rows)} species {len(order)} | reviewed verdicts joined {reviewed_in} (of 80; the rest were powo/treeoflife, filtered out)")
def b64(p, s=240):
    im = Image.open(p).convert("RGB"); im.thumbnail((s, s)); buf = io.BytesIO(); im.save(buf, "JPEG", quality=72)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
vcol = {"real form": "#27ae60", "junk": "#c0392b", "unsure": "#7f8c8d", "unmarked": "#7f8c8d", "wrong species": "#2c7fb8"}
secs = []
for sr, b in enumerate(order, 1):
    v = by[b]; cards = [f'<figure class="t"><img loading="lazy" src="{b64(typ[b])}"><figcaption>typical · pigment {v[0]["median"]:.2f}</figcaption></figure>']
    for c in v:
        vd = verdict.get(c["path"], ""); badge = f'<span class="b" style="background:{vcol[vd]}">{vd}</span>' if vd else ""
        lk = link(c["path"]); a = f' · <a href="{lk}" target="_blank">iNat</a>' if lk else ""
        cards.append(f'<figure data-id="{html.escape(fname(c["path"]))}"><img loading="lazy" src="{b64(c["path"])}"><figcaption>{badge}pigment {c["anth"]:.2f} · {src(c["path"])}{a}<br><label><input type="checkbox"> real form</label></figcaption></figure>')
    secs.append(f'<section data-sp="{html.escape(b.lower())}"><h2>{sr}. <i>{html.escape(b)}</i> <small>{len(v)} candidate{"s" if len(v) > 1 else ""}</small></h2><div class="g">{"".join(cards)}</div></section>')
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>Hidden color forms: {len(rows)} candidates</title><style>
body{{font:15px system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}}
header{{position:sticky;top:0;background:#222;color:#fff;padding:10px 16px;display:flex;gap:12px;align-items:center;z-index:2}}
header input[type=search]{{width:260px;font:14px system-ui;padding:5px}} header textarea{{flex:1;height:36px;font:12px monospace}}
button{{font:14px system-ui;padding:5px 12px;border-radius:6px;border:1px solid #888;cursor:pointer;background:#fff}}
.intro{{max-width:1180px;margin:14px auto;padding:0 16px}} section{{max-width:1180px;margin:14px auto;background:#fff;padding:8px 16px 12px;border-radius:8px;box-shadow:0 1px 4px #0002;scroll-margin-top:70px}}
h2{{font-size:18px;margin:6px 0}} h2 small{{color:#777;font-weight:normal}} .g{{display:flex;flex-wrap:wrap;gap:10px}}
figure{{margin:0;width:240px}} figure img{{width:240px;height:200px;object-fit:contain;background:#eee;border-radius:4px}} figure.t img{{outline:3px solid #bbb}}
figcaption{{font-size:12px;color:#555}} .b{{color:#fff;border-radius:3px;padding:0 4px;margin-right:4px}}</style></head><body>
<header><b id="n"></b><input type="search" id="q" placeholder="filter species…"><textarea id="out" readonly></textarea><button id="copy">Copy ticked</button></header>
<div class="intro"><p>{len(rows)} photos with no pink/purple/red pigment in {len(order)} normally pigmented species (herbarium/illustration sources removed). Species are ordered by how far the photo is from the species' usual color; the first photo in each row (gray frame) is typical. Colored badges are your verdicts from the two review rounds. Tick <b>real form</b> on any photo and press <b>Copy ticked</b> to send them back. Known junk to expect: foliage-only frames, tiny cut-outs, orange flowers (orange reads as pigment-free).</p></div>
{"".join(secs)}
<script>
const q=document.getElementById('q'),out=document.getElementById('out');
function upd(){{const t=[...document.querySelectorAll('figure[data-id] input:checked')].map(i=>i.closest('section').querySelector('i').textContent+' '+i.closest('figure').dataset.id);
 out.value='forms-tagged: '+t.join(' · ');document.getElementById('n').textContent=t.length+' ticked';}}
document.addEventListener('change',e=>{{if(e.target.type==='checkbox')upd();}});
q.oninput=()=>{{const v=q.value.toLowerCase();document.querySelectorAll('section').forEach(s=>s.style.display=s.dataset.sp.includes(v)?'':'none');}};
document.getElementById('copy').onclick=()=>{{out.select();try{{navigator.clipboard.writeText(out.value)}}catch(e){{}};document.execCommand('copy');document.getElementById('copy').textContent='Copied';}};
upd();</script></body></html>"""
open(O / "hidden_forms_browse.html", "w").write(page)
print("HTML", round((O / "hidden_forms_browse.html").stat().st_size / 1e6, 1), "MB,", len(order), "sections")
