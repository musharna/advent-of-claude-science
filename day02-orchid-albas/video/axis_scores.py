"""Scores on the white-flower direction for the C. acaule HELD-OUT halves (white test, ordinary test; same split as STEP 2)
+ license (white: alba manifest.json; ordinary: image DB by exact local_path)."""
import csv, json, signal, sqlite3, sys
from pathlib import Path
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
ALBA = Path("/home/mjarnold/collect/alba_2026-11")
norm = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
fuse = lambda a, b: norm(np.concatenate([norm(a.astype(np.float32)), norm(b.astype(np.float32))], 1))
E = np.load(ALBA / "emb_all.npz"); ek, ok = E["kind"], E["ok"] == 1
EX = fuse(E["feat_v8"], E["feat_v9cw05"]); ekey = np.array([str(k).split(":", 1)[-1] for k in E["key"]])
alba_obs = {l.strip() for l in open(ALBA / "meta/ALBA_OBS_IDS.txt") if l.strip()}
al = np.where((ek == "alba") & ok)[0]; db_all = np.where((ek == "db") & ok)[0]
db = np.array([j for j in db_all if ekey[j].split("_")[0] not in alba_obs])
r = np.random.default_rng(0); al = r.permutation(al); db = r.permutation(db)
al_tr, al_te = al[: len(al) // 2], al[len(al) // 2:]; db_tr, db_te = db[: len(db) // 2], db[len(db) // 2:]
w = EX[al_tr].mean(0) - EX[db_tr].mean(0)
man = {str(m["obs_id"]): m for m in json.load(open(ALBA / "meta/manifest.json"))}
con = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
ACA = {lp: (li, u) for lp, li, u in con.execute("select local_path, license, url from images where genus='Cypripedium' and species='acaule' and local_path is not null")}
rows = []
for j in al_te:
    m = man[ekey[j]]
    rows.append(dict(kind="white", path=str(E["path"][j]), score=float(EX[j] @ w), obs=ekey[j], photo_id=m["photo_id"], license=m["license"] or "all-rights-reserved"))  # iNat license_code None = all rights reserved
for j in db_te:
    lp = str(E["path"][j]).split("/images/", 1)[1]
    hit = ACA.get(lp)
    rows.append(dict(kind="ordinary", path=str(E["path"][j]), score=float(EX[j] @ w), obs=ekey[j].split("_")[0],
                     photo_id=hit[1].split("/photos/")[1].split("/")[0] if hit and hit[1] and "/photos/" in hit[1] else "", license=hit[0] if hit else ""))
with open("acaule_axis.csv", "w") as f:
    wr = csv.DictWriter(f, fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
for k in ("white", "ordinary"):
    s = np.array([d["score"] for d in rows if d["kind"] == k])
    print(k, len(s), "open", sum(d["license"] in ("cc0", "cc-by", "cc-by-sa") for d in rows if d["kind"] == k), "q05/50/95", np.round(np.quantile(s, [.05, .5, .95]), 4))
