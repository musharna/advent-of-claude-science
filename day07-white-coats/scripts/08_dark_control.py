"""POST-HOC control (not in PREREG): does w score project-sourced NON-white aberrants (melanistic/erythristic) above normals?
If w were pure whiteness these should score at or below normals; if it encodes 'aberrant-project photo style', above.
Fetch (API 1.1 s), download, embed on CPU with the same model, score on the same w. plantcad2 env. Run from pilot dir."""
import json, os, sys, time, signal, random, urllib.request, urllib.parse
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
sys.path.insert(0, sys.path[0]); from lib import auc, direction, observer_split
H = {"User-Agent": "advent-research/1.0"}
SP = {"Sciurus carolinensis": 46017, "Odocoileus virginianus": 42223, "Procyon lotor": 41663, "Tamias striatus": 46217, "Turdus migratorius": 12727,
      "Buteo jamaicensis": 5212, "Passer domesticus": 13858, "Corvus brachyrhynchos": 8021}
man = json.load(open("data/manifest.json")); have = {x["obs_id"] for x in man}
out = "data/dark_manifest.json"
if not os.path.exists(out):
    rows = []
    for sp, tid in SP.items():
        for v in ["melanistic", "erythristic"]:
            time.sleep(1.1)
            u = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode({"project_id": 4388, "taxon_id": tid, "captive": "false", "field:Aberrant type": v, "per_page": 200})
            for o in json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))["results"]:
                vals = {f["value"] for f in o.get("ofvs", []) if f["field_id"] == 7878}
                if not o["photos"] or o["id"] in have or vals != {v}: continue
                p = o["photos"][0]
                if p.get("license_code") and "inaturalist-open-data" in p["url"]:
                    rows.append({"obs_id": o["id"], "photo_id": p["id"], "license": p["license_code"], "species": sp, "aberrant": v,
                                 "user_id": o["user"]["id"], "url": p["url"].replace("/square.", "/medium.")})
    random.Random(1).shuffle(rows); keep, n = [], {}
    for r in rows:
        if n.get(r["species"], 0) < 120: keep.append(r); n[r["species"]] = n.get(r["species"], 0) + 1
    json.dump(keep, open(out, "w"), indent=0); print("fetched", n, flush=True)
dark = json.load(open(out))
os.makedirs("images", exist_ok=True)
for r in dark:
    p = f"images/{r['photo_id']}.jpg"
    if not os.path.exists(p):
        time.sleep(0.3); b = urllib.request.urlopen(urllib.request.Request(r["url"], headers=H), timeout=60).read(); open(p, "wb").write(b)
import torch, open_clip
from PIL import Image
torch.set_num_threads(6)
model, _, pre = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2"); model.eval()
ok = [r for r in dark if Image.open(f"images/{r['photo_id']}.jpg").format in ("JPEG", "PNG")]
with torch.no_grad():
    Ed = torch.nn.functional.normalize(torch.cat([model.encode_image(torch.stack([pre(Image.open(f"images/{r['photo_id']}.jpg").convert("RGB")) for r in ok[i:i + 32]]))
                                                   for i in range(0, len(ok), 32)]), dim=-1).numpy()
# CPU-vs-GPU embedding agreement on 16 manifest photos (positive control that the same model/preprocess is used)
Z = np.load("data/emb.npz"); ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
chk = [x for x in man if x["photo_id"] in ix][:16]
with torch.no_grad(): Ec = torch.nn.functional.normalize(model.encode_image(torch.stack([pre(Image.open(f"images/{x['photo_id']}.jpg").convert("RGB")) for x in chk])), dim=-1).numpy()
cos = (Ec * Z["emb"][[ix[x["photo_id"]] for x in chk]]).sum(1); print("CPU vs GPU emb cosine min", cos.min()); assert cos.min() > 0.99
man = [x for x in man if x["photo_id"] in ix]; E = Z["emb"][[ix[x["photo_id"]] for x in man]]
sp = np.array([x["species"] for x in man]); y = np.array([x["label"] for x in man]); grp = np.array([x["group"] for x in man]); users = np.array([x["user_id"] for x in man])
bi = np.flatnonzero(grp == "build"); A = observer_split(users[bi]); w = direction(E[bi[A]], y[bi[A]]); s = E @ w; sd = Ed @ w
dsp = np.array([r["species"] for r in ok]); dab = np.array([r["aberrant"] for r in ok]); res = {}
for t in SP:
    for v in ["melanistic", "erythristic"]:
        k = (dsp == t) & (dab == v)
        if k.sum() < 8: continue
        nk = (sp == t) & (y == 0) & (~np.isin(np.arange(len(sp)), bi[A]))  # normals not used to build w
        res[f"{t} {v}"] = {"n": int(k.sum()), "auc_vs_normal": auc(np.r_[sd[k], s[nk]], np.r_[np.ones(k.sum()), np.zeros(nk.sum())])}
        print(t, v, res[f"{t} {v}"], flush=True)
json.dump(res, open("data/dark_control.json", "w"), indent=1)
