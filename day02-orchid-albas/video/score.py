"""Score every gallery photo of given species on the model's 'white form' direction (rebuilt exactly as STEP 2:
mean(C. acaule alba train half) - mean(db train half), fused v8+v9cw05 features). Writes scores_<species>.csv."""
import collections, csv, signal, sqlite3, sys
from pathlib import Path
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
ARCH = Path("/home/mjarnold/collect/covfix/arch_v9c_full"); ALBA = Path("/home/mjarnold/collect/alba_2026-11")
SPECIES = sys.argv[1:]
norm = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
fuse = lambda a, b: norm(np.concatenate([norm(a.astype(np.float32)), norm(b.astype(np.float32))], 1))
E = np.load(ALBA / "emb_all.npz"); ek, ok = E["kind"], E["ok"] == 1
EX = fuse(E["feat_v8"], E["feat_v9cw05"]); ekey = np.array([str(k).split(":", 1)[-1] for k in E["key"]])
alba_obs = {l.strip() for l in open(ALBA / "meta/ALBA_OBS_IDS.txt") if l.strip()}
al = np.where((ek == "alba") & ok)[0]; db_all = np.where((ek == "db") & ok)[0]
db = np.array([j for j in db_all if ekey[j].split("_")[0] not in alba_obs])
r = np.random.default_rng(0); al = r.permutation(al); db = r.permutation(db)
w = EX[al[: len(al) // 2]].mean(0) - EX[db[: len(db) // 2]].mean(0)
A = dict(np.load(ARCH / "index.npz")); sel = (A["kind"] == "gal") & (A["rank"] < 256) & np.isin(A["binomial"], SPECIES)
gi = np.where(sel)[0]; pos = np.full(len(A["kind"]), -1); pos[gi] = np.arange(len(gi))
F = {t: np.zeros((len(gi), d), np.float16) for t, d in (("v8", 768), ("v9cw05", 1024))}; seen = np.zeros(len(gi), bool)
for p in sorted(ARCH.glob("shard_*.npz")):
    z = dict(np.load(p)); m = pos[z["idx"]] >= 0
    for t in F: F[t][pos[z["idx"][m]]] = z[f"feat_{t}"][m]
    seen[pos[z["idx"][m]]] = True
assert seen.all(), (~seen).sum()
s = fuse(F["v8"], F["v9cw05"]) @ w
con = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
for sp in SPECIES:
    g, e = sp.split()
    ix = [i for i in range(len(gi)) if A["binomial"][gi[i]] == sp]
    rows = []
    for i in ix:
        sid = str(A["source_id"][gi[i]])
        hit = con.execute("select source, local_path, license, url from images where source_id=? and genus=? and species=?", (sid, g, e)).fetchone()
        rows.append(dict(source_id=sid, score=float(s[i]), source=hit[0] if hit else "", local_path=hit[1] if hit else "",
                         license=hit[2] if hit else "", url=hit[3] if hit else ""))
    rows.sort(key=lambda d: d["score"])
    with open(f"scores_{g}_{e}.csv", "w") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0]); wr.writeheader(); wr.writerows(rows)
    print(sp, len(rows), "resolved", sum(bool(d["local_path"]) for d in rows), "permissive", sum(d["license"] in ("cc0", "cc-by", "cc-by-sa") for d in rows))
