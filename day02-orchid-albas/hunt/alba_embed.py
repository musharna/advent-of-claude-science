"""Alba cluster check (pre-registered, vendi_orchidclip_ideas_2026-11-08.md STEP 2): embed C. acaule DB rows
(production gallery gate, no cap), C. reginae rows (K-plant), and the 1,695 albiflorum photos with v8 + v9cw05,
fp16 GPU, one decode (384 thumbnail) for all; albiflorum also raw-decoded (app readout).
Usage (desktop, jobd --gpu): venv/bin/python alba_embed.py OUT.npz"""
import json, os, signal, sys, time, sqlite3
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
import numpy as np, torch
from PIL import Image
SRC = "/home/mjarnold/collect/deploy_v14/src"; sys.path.insert(0, SRC); os.chdir(SRC)
from scripts.score_clip_versions import OpenCLIPEmbedder
from orchid_clip.subfamilies import ORCHID_SUBFAMS_SQL as S
ROOT = "/home/mjarnold/orchid-data/images"; A = "/home/mjarnold/collect/alba_2026-11"
CK = {"v8": "/home/mjarnold/orchid_clip_v8/epoch_5", "v9cw05": "/home/mjarnold/collect/covfix/wise05"}
excl = set(open(f"{A}/meta/ALBA_OBS_IDS.txt").read().split())
c = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
def rows(b):  # production gallery gate (build_v8_prototypes_full.load_prototype_rows_canonical WHERE), no cap
    q = f"""SELECT source, source_id, local_path FROM images WHERE downloaded=1 AND is_flower=1 AND species IS NOT NULL AND species!=''
      AND genus IS NOT NULL AND local_path IS NOT NULL AND LOWER(species) NOT IN ('hybrid','species','sp','sp.','spp','spp.','hybr','hyb','unknown','indet')
      AND (quality_score IS NULL OR quality_score >= 0.3)
      AND (subfamily IN {S} OR (subfamily IS NULL AND genus IN (SELECT DISTINCT genus FROM images WHERE subfamily IN {S})))
      AND COALESCE(species_accepted, genus||' '||species) = ?"""
    out = []
    for src, sid, lp in c.execute(q, (b,)):
        if src == "inaturalist" and sid.split("_")[0] in excl: continue
        out.append((f"{src}:{sid}", lp if lp.startswith("/") else os.path.join(ROOT, lp)))
    return out
db, pl = rows("Cypripedium acaule"), rows("Cypripedium reginae")
man = json.load(open(f"{A}/meta/manifest.json"))
al = [(f"alba:{m['obs_id']}", f"{A}/images/{m['obs_id']}.jpg") for m in man]
print(f"rows: DB acaule {len(db)}, plant reginae {len(pl)}, alba {len(al)}", flush=True)
items = [("db", k, p, 1) for k, p in db] + [("plant", k, p, 1) for k, p in pl] + [("alba", k, p, 1) for k, p in al] + [("alba_raw", k, p, 0) for k, p in al]
dev = torch.device("cuda"); M, P = {}, {}
for t, d in CK.items():
    e = OpenCLIPEmbedder(d, "cpu"); M[t] = e.model.to(dev).eval().half(); P[t] = e.preprocess
class DS(torch.utils.data.Dataset):
    def __len__(self): return len(items)
    def __getitem__(self, i):
        _, _, p, thumb = items[i]; ok = 1
        try:
            im = Image.open(p).convert("RGB")
            if thumb and max(im.size) > 384: im.thumbnail((384, 384), Image.Resampling.BILINEAR)  # production decode_all
            im.load()
        except (OSError, ValueError): im, ok = Image.new("RGB", (384, 384)), 0
        return [P[t](im) for t in CK], ok, i
F = {t: np.zeros((len(items), 768 if t == "v8" else 1024), np.float16) for t in CK}; OK = np.zeros(len(items), np.int8); t0 = time.time()
with torch.no_grad():
    for xs, ok, ix in torch.utils.data.DataLoader(DS(), batch_size=128, num_workers=8, pin_memory=True):
        for t, x in zip(CK, xs):
            f = torch.nn.functional.normalize(M[t].encode_image(x.to(dev, non_blocking=True).half()).float(), dim=-1)
            F[t][ix.numpy()] = f.cpu().numpy().astype(np.float16)
        OK[ix.numpy()] = ok.numpy()
np.savez(sys.argv[1], kind=np.array([x[0] for x in items]), key=np.array([x[1] for x in items]), path=np.array([x[2] for x in items]),
         ok=OK, feat_v8=F["v8"], feat_v9cw05=F["v9cw05"])
print(f"ALBA_EMBED_DONE {len(items)} in {time.time()-t0:.0f}s, unreadable {int((OK==0).sum())}", flush=True)
if (OK == 0).sum() > 0.02 * len(items): sys.exit("FAIL: >2% unreadable")
