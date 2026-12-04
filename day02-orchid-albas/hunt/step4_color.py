"""STEP 4 whole-gallery hunt GPU pass (pre-registered: memory grill_hidden_forms_2026-11-08.md STEP 4). Stage A (15/species) ->
pigmented species (median anth_frac >= 0.30 over >= 8 masked) -> Stage B (top 25% by w) -> candidates (anth <= 0.05) + top-40 sheet.
Focal rule + color stats copied verbatim from color_pilot.py / color_3b.py. assetgen env: python -s step4_color.py LIST.json OUT_DIR"""
import json, os, sys, time, signal, statistics
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(4 * 3600)
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path
import numpy as np, torch
from PIL import Image, ImageDraw
from transformers import Sam3Model, Sam3Processor
W = Path.home() / ".cache/asset-gen/weights/sam3"
LST = json.load(open(sys.argv[1])); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
t0 = time.time(); model = Sam3Model.from_pretrained(W, dtype=torch.bfloat16).to("cuda").eval(); proc = Sam3Processor.from_pretrained(W)
print(f"loaded {time.time()-t0:.1f}s", flush=True)
def rgb2hsv(a):
    a = a.astype(np.float32) / 255; mx, mn = a.max(1), a.min(1); d = mx - mn; s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    r_, g_, b_ = a[:, 0], a[:, 1], a[:, 2]; h = np.zeros_like(mx); nz = d > 1e-6
    hr = (mx == r_) & nz; hg = (mx == g_) & nz & ~hr; hb = nz & ~hr & ~hg
    h[hr] = ((g_ - b_)[hr] / d[hr]) % 6; h[hg] = (b_ - r_)[hg] / d[hg] + 2; h[hb] = (r_ - g_)[hb] / d[hb] + 4
    return h * 60, s, mx
done = {}; ck = out / "step4_measures.json"
if ck.exists(): done = json.load(open(ck)); print(f"resuming with {len(done)} measured", flush=True)
errs = []
def measure(x):
    if x["id"] in done: return done[x["id"]]
    try:
        im = Image.open(x["path"]).convert("RGB")
    except Exception as e:
        errs.append((x["id"], repr(e)[:120])); done[x["id"]] = {"err": repr(e)[:120]}; return done[x["id"]]
    if max(im.size) > 1024: im.thumbnail((1024, 1024))
    inp = proc(images=im, text="flower", return_tensors="pt").to("cuda"); inp["pixel_values"] = inp["pixel_values"].to(torch.bfloat16)
    with torch.no_grad(): o = model(**inp)
    r = proc.post_process_instance_segmentation(o, threshold=0.5, mask_threshold=0.5, target_sizes=[im.size[::-1]])[0]
    rec = {"n_inst": int(len(r["masks"]))}; a = np.asarray(im); H, Wd = a.shape[:2]
    if len(r["masks"]):
        m = r["masks"].bool().cpu().numpy(); hd = np.hypot(H, Wd) / 2; best, bi = -1, -1
        for j, mm in enumerate(m):
            ys, xs = np.nonzero(mm)
            if not len(ys): continue
            sc = len(ys) / (H * Wd) * (1 - np.hypot(ys.mean() - H / 2, xs.mean() - Wd / 2) / hd)
            if sc > best: best, bi = sc, j
        if bi >= 0:
            mm = m[bi]; px = a[mm]; h, s, v = rgb2hsv(px); col = s >= 0.20
            rec.update(area_frac=float(mm.mean()), white_frac=float(((s < 0.20) & (v > 0.55)).mean()),
                       green_frac=float((col & (h >= 60) & (h <= 170)).mean()), anth_frac=float(((s >= 0.25) & (v >= 0.20) & ((h >= 270) | (h < 20))).mean()))
    done[x["id"]] = rec
    if len(done) % 2000 == 0:
        json.dump(done, open(ck, "w")); print(f"{len(done)} measured, {time.time()-t0:.0f}s", flush=True)
    return rec
ok = lambda r: r.get("anth_frac") is not None and r["anth_frac"] == r["anth_frac"]
# Stage A
bysp = {}
for x in LST["A"]: bysp.setdefault(x["binomial"], []).append((x, measure(x)))
json.dump(done, open(ck, "w"))
med = {b: statistics.median(r["anth_frac"] for _, r in v if ok(r)) for b, v in bysp.items() if sum(ok(r) for _, r in v) >= 8}
pig = sorted(b for b, m in med.items() if m >= 0.30)
print(f"STAGE A: {len(LST['A'])} photos, {len(bysp)} spp, {len(med)} with >=8 masked, pigmented {len(pig)}, errors {len(errs)}, {time.time()-t0:.0f}s", flush=True)
# Stage B
nB = 0
for b in pig:
    for x in LST["B"].get(b, []): measure(x); nB += 1
json.dump(done, open(ck, "w"))
print(f"STAGE B: {nB} pool rows over {len(pig)} spp, total measured {len(done)}, errors {len(errs)}, {time.time()-t0:.0f}s", flush=True)
if len(errs) > 0.05 * len(done): sys.exit(f"FAIL: {len(errs)} image errors > 5%: {errs[:5]}")
cands, best = [], []
for b in pig:
    seen = {}
    for x in bysp[b] + [(x, done[x["id"]]) for x in LST["B"].get(b, [])]: seen[x[0]["id"] if isinstance(x, tuple) else x["id"]] = x
    rows = [(x, r) for x, r in seen.values() if ok(r)]
    c = [(x, r) for x, r in rows if r["anth_frac"] <= 0.05]
    cands += [{"binomial": b, "id": x["id"], "path": x["path"], "anth": r["anth_frac"], "wpct": x["wpct"], "area": r["area_frac"], "median": med[b]} for x, r in c]
    if c:
        x, r = min(c, key=lambda t: (t[1]["anth_frac"], -t[0]["wpct"]))
        typ = min(((xx, rr) for xx, rr in bysp[b] if ok(rr)), key=lambda t: abs(t[1]["anth_frac"] - med[b]))
        best.append({"binomial": b, "gap": med[b] - r["anth_frac"], "median": med[b], "cand": {"id": x["id"], "path": x["path"], "anth": r["anth_frac"], "wpct": x["wpct"], "area": r["area_frac"]}, "typ_path": typ[0]["path"]})
best.sort(key=lambda d: (-d["gap"], -d["cand"]["wpct"]))
json.dump({"pigmented": pig, "medians": med, "candidates": cands, "best_per_species": best, "errors": errs}, open(out / "step4_result.json", "w"), indent=1)
print(f"CANDIDATES: {len(cands)} photos in {len(best)} of {len(pig)} pigmented spp", flush=True)
src = lambda p: Path(p).name.split("_")[0]
top = best[:40]; Hh = 340; sheet = Image.new("RGB", (1220, ((len(top) + 1) // 2) * Hh), "white"); d = ImageDraw.Draw(sheet)
def tile(p):
    im = Image.open(p).convert("RGB"); im.thumbnail((300, 300)); return im
for i, e in enumerate(top):
    x0 = (i % 2) * 610; y0 = (i // 2) * Hh
    sheet.paste(tile(e["typ_path"]), (x0, y0)); sheet.paste(tile(e["cand"]["path"]), (x0 + 305, y0))
    d.text((x0 + 4, y0 + 304), f"#{i+1} {e['binomial']} | typical pigment {e['median']:.2f}", fill="black")
    d.text((x0 + 4, y0 + 320), f"cand {e['cand']['anth']:.2f} | w-pct {e['cand']['wpct']:.2f} | area {e['cand']['area']:.3f} | {src(e['cand']['path'])}", fill="black")
sheet.save(out / "step4_top40_sheet.jpg", quality=85)
print(f"STEP4 DONE {time.time()-t0:.0f}s; sheet {len(top)} pairs", flush=True)
