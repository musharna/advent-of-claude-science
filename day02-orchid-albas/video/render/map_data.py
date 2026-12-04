"""2D map of C. acaule TRAINING-half embeddings (the photos that define the white direction):
x = position along the unit white direction w, y = top principal component of what's left. Writes map.json."""
import json, signal, sqlite3, sys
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
r = np.random.default_rng(0); al = r.permutation(al); db = r.permutation(db)  # identical split to forms_step2.py
al_tr, db_tr = al[: len(al) // 2], db[: len(db) // 2]
w = EX[al_tr].mean(0) - EX[db_tr].mean(0); wu = w / np.linalg.norm(w)
tr = np.concatenate([al_tr, db_tr]); X = EX[tr]; mu = X.mean(0)
print("X", X.shape, flush=True); x = (X - mu) @ wu; R = (X - mu) - np.outer(x, wu)
_, s, Vt = np.linalg.svd(R - R.mean(0), full_matrices=False); y = (R - R.mean(0)) @ Vt[0]
# plain PCA too, to report honestly whether albas separate without being told
_, s2, V2 = np.linalg.svd(X - mu, full_matrices=False); p1, p2 = (X - mu) @ V2[0], (X - mu) @ V2[1]
lab = np.array([1] * len(al_tr) + [0] * len(db_tr))
def auc(v):
    o = np.argsort(v); rk = np.empty(len(v)); rk[o] = np.arange(1, len(v) + 1); n1 = lab.sum(); n0 = len(lab) - n1
    return (rk[lab == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
print(f"train albas {len(al_tr)} ordinary {len(db_tr)} | AUC along w {auc(x):.3f} | plain PC1 {max(auc(p1),1-auc(p1)):.3f} PC2 {max(auc(p2),1-auc(p2)):.3f} | PC1 var share {s2[0]**2/(s2**2).sum():.3f}")
man = {str(m["obs_id"]): m for m in json.load(open(ALBA / "meta/manifest.json"))}
con = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
ACA = {lp: (li, u) for lp, li, u in con.execute("select local_path, license, url from images where genus='Cypripedium' and species='acaule' and local_path is not null")}
out = []
for i, j in enumerate(tr):
    p = str(E["path"][j])
    if lab[i]: m = man[ekey[j]]; li, pid = m["license"], str(m["photo_id"])
    else:
        h = ACA.get(p.split("/images/", 1)[1]); li = h[0] if h else None
        pid = h[1].split("/photos/")[1].split("/")[0] if h and h[1] and "/photos/" in h[1] else ""
    out.append(dict(kind="white" if lab[i] else "ordinary", x=float(x[i]), y=float(y[i]), pc1=float(p1[i]), pc2=float(p2[i]), path=p, obs=ekey[j].split("_")[0], photo_id=pid, license=li))
TE = np.concatenate([al[len(al) // 2:], db[len(db) // 2:]])  # held-out halves: projected into the same map, never used to fit it
xt = (EX[TE] - mu) @ wu; Rt = (EX[TE] - mu) - np.outer(xt, wu); yt = (Rt - R.mean(0)) @ Vt[0]
pt1, pt2 = (EX[TE] - mu) @ V2[0], (EX[TE] - mu) @ V2[1]
test = {str(E["path"][j]): dict(x=float(xt[i]), y=float(yt[i]), pc1=float(pt1[i]), pc2=float(pt2[i])) for i, j in enumerate(TE)}
cw, co = EX[al_tr].mean(0) - mu, EX[db_tr].mean(0) - mu
json.dump(dict(mu_w=float(mu @ w), wnorm=float(np.linalg.norm(w)), test=test, cent_pc={"white": [float(cw @ V2[0]), float(cw @ V2[1])], "ord": [float(co @ V2[0]), float(co @ V2[1])]}, rows=out, cent_white=[float(x[lab == 1].mean()), float(y[lab == 1].mean())], cent_ord=[float(x[lab == 0].mean()), float(y[lab == 0].mean())]), open("map.json", "w"))
print("open-licensed:", {k: sum(1 for o in out if o["kind"] == k and o["license"] in ("cc0", "cc-by", "cc-by-sa")) for k in ("white", "ordinary")})
