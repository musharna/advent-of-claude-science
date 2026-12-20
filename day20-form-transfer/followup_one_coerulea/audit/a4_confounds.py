"""(3) AOS confounds: award metadata (year, country, event, award type), photo style (size, border brightness/
saturation = background), photos per plant, and whether the OrchidCLIP score survives within strata."""
import signal, sys, csv, re
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
from PIL import Image
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
REC = {r["AwardID"]: r for r in csv.DictReader(open("/home/mjarnold/advent-of-claude-science/day19-color-forms/round1/data/aos/records.tsv"), delimiter="\t")}
def style(i):
    im = Image.open("/mnt/c/advent-bulk/color-forms/aos/" + P[i]["id"].split("/")[-1] + ".jpg").convert("RGB")
    w, h = im.size; im.thumbnail((256, 256)); a = np.asarray(im.convert("HSV")).astype(float) / 255
    b = np.r_[a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)]
    return dict(w=w, h=h, aspect=w / h, border_v=b[:, 2].mean(), border_s=b[:, 1].mean(), border_dark=(b[:, 2] < .25).mean())
rows = []
for t in TGT:
    we = shared(DIR_E, t)
    for p in PL:
        if p["species"] != t: continue
        aw = [P[r]["id"].split("/")[-1].split("_")[0] for r in p["rows"]]
        recs = [REC[a] for a in set(aw)]
        st = [style(r) for r in p["rows"]]
        rows.append(dict(species=t, plant=p["plant"], cls=p["rec"], y=p["rec"] == "coerulea",
            score=float(EA[p["rows"]].mean(0) @ we), n_photos=len(p["rows"]), n_awards=len(set(aw)),
            year=np.mean([int(r["EventDateString"][-4:]) for r in recs]), country=recs[0]["CountryRegionCode"],
            event=recs[0]["EventName"], award=recs[0]["AwardTypeCode"], epithet=recs[0]["Epithet"], cultivar=recs[0]["CultivarName"],
            **{k: np.mean([s[k] for s in st]) for k in st[0]}))
with open("a4_plants.tsv", "w") as f:
    w = csv.DictWriter(f, rows[0].keys(), delimiter="\t"); w.writeheader(); w.writerows(rows)
def A(key, sub=None):
    v = []
    for t in TGT:
        R = [r for r in rows if r["species"] == t and (sub is None or sub(r))]
        v.append(auc([r[key] for r in R if r["y"]], [r[key] for r in R if not r["y"]]))
    return np.nanmean(v), v
print("Does metadata/style alone separate coerulea from light? (mean within-species AUC, either direction is a confound)")
for k in ("year", "n_photos", "n_awards", "w", "aspect", "border_v", "border_s", "border_dark"):
    m, v = A(k); print(f"  {k:12s} {m:.3f}  per-species " + " ".join(f"{x:.2f}" for x in v))
print("Country / award type / year by class:")
for k in ("country", "award"):
    for c in (True, False):
        vals = [r[k] for r in rows if r["y"] == c]
        print(f"  {k} {'coer' if c else 'light'}:", sorted({x: vals.count(x) for x in set(vals)}.items(), key=lambda z: -z[1])[:6])
print("OrchidCLIP score within strata:")
for name, sub in (("US only", lambda r: r["country"] == "US"), ("year>=2015", lambda r: r["year"] >= 2015), ("year<2015", lambda r: r["year"] < 2015),
                  ("dark border (border_v<.3)", lambda r: r["border_v"] < .3), ("light border (>=.3)", lambda r: r["border_v"] >= .3),
                  ("1 photo/plant", lambda r: r["n_photos"] == 1)):
    m, v = A("score", sub); n = sum(sub(r) for r in rows); print(f"  {name:26s} n={n:3d} mean A {m:.3f}  " + " ".join(f"{x:.2f}" for x in v))
# residual check: within species, correlate score with style covariates inside each class
from scipy.stats import spearmanr
for k in ("border_v", "border_s", "year", "w"):
    rr = [spearmanr([r[k] for r in rows if r["species"] == t and r["y"] == c], [r["score"] for r in rows if r["species"] == t and r["y"] == c])[0]
          for t in TGT for c in (True, False) if sum(r["species"] == t and r["y"] == c for r in rows) >= 5]
    print(f"  within species x class Spearman(score, {k}) median {np.nanmedian(rr):+.2f}")
# same cultivar under several plants? (plant key = species|cultivar, so duplicates would be name variants)
cv = {}
for r in rows: cv.setdefault((r["species"], re.sub(r"[^a-z]", "", r["cultivar"].lower())), []).append(r["plant"])
print("cultivar keys mapping to >1 plant:", {k: v for k, v in cv.items() if len(v) > 1})
