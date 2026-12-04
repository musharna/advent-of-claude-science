"""STEP 4 PREP (pre-registered in memory grill_hidden_forms_2026-11-08.md STEP 4; reuses STEP 2 code verbatim for w). Base: STEP 2 (pre-registered: memory grill_hidden_forms_2026-11-08.md 'STEP 2').
Mean-difference 'white form' direction learned on C. acaule alba vs DB, tested for transfer to Flickr alba-captioned
gallery rows of other species (within-species percentile), against a Flickr non-form null and label-permuted directions.
Usage (desktop): sd-scripts venv python forms_step2.py OUT.json"""
import json, sys, time, signal, collections, re, sqlite3
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1800)
import numpy as np
from pathlib import Path
from sklearn.metrics import roc_auc_score
t0 = time.time(); ARCH = Path("/home/mjarnold/collect/covfix/arch_v9c_full"); ALBA = Path("/home/mjarnold/collect/alba_2026-11")
norm = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
A = dict(np.load(ARCH / "index.npz")); gal = (A["kind"] == "gal") & (A["rank"] < 256); gi = np.where(gal)[0]
pos = np.full(len(A["kind"]), -1); pos[gi] = np.arange(len(gi))
F = {t: np.zeros((len(gi), d), np.float16) for t, d in (("v8", 768), ("v9cw05", 1024))}; seen = np.zeros(len(gi), bool)
for p in sorted(ARCH.glob("shard_*.npz")):
    z = dict(np.load(p)); m = pos[z["idx"]] >= 0
    for t in F: F[t][pos[z["idx"][m]]] = z[f"feat_{t}"][m]
    seen[pos[z["idx"][m]]] = True
if not seen.all(): sys.exit(f"FAIL: {(~seen).sum()} gallery rows without features")
fuse = lambda a, b: norm(np.concatenate([norm(a.astype(np.float32)), norm(b.astype(np.float32))], 1))
X = fuse(F["v8"], F["v9cw05"]); B = A["binomial"][gi]; S = A["source_id"][gi]
by = collections.defaultdict(list)
for i, b in enumerate(B.tolist()): by[b].append(i)
gkey = {(s, b): i for i, (s, b) in enumerate(zip(S.tolist(), B.tolist()))}
print(f"loaded {len(gi)} gallery rows, {len(by)} species, {time.time()-t0:.0f}s", flush=True)

# ---- training data
E = np.load(ALBA / "emb_all.npz"); ek, ok = E["kind"], E["ok"] == 1
EX = fuse(E["feat_v8"], E["feat_v9cw05"]); ekey = np.array([str(k).split(":", 1)[-1] for k in E["key"]])
alba_obs = {l.strip() for l in open(ALBA / "meta/ALBA_OBS_IDS.txt") if l.strip()}
al = np.where((ek == "alba") & ok)[0]; db_all = np.where((ek == "db") & ok)[0]
db = np.array([j for j in db_all if ekey[j].split("_")[0] not in alba_obs]); print(f"alba {len(al)} | db {len(db_all)} -> {len(db)} after dropping alba obs ids", flush=True)
r = np.random.default_rng(0); al = r.permutation(al); db = r.permutation(db)
al_tr, al_te = al[: len(al) // 2], al[len(al) // 2:]; db_tr, db_te = db[: len(db) // 2], db[len(db) // 2:]
direction = lambda a_ix, d_ix: EX[a_ix].mean(0) - EX[d_ix].mean(0)
w = direction(al_tr, db_tr)
def pct(v, ref): ref = np.asarray(ref); return float((ref < v).mean() + 0.5 * (ref == v).mean())

# P1 held-out AUC
auc = float(roc_auc_score(np.r_[np.ones(len(al_te)), np.zeros(len(db_te))], np.r_[EX[al_te] @ w, EX[db_te] @ w]))
# P2 harness: held-out rows scored against C. acaule gallery rows not used in training
ac = by["Cypripedium acaule"]; tr_keys = set(ekey[db_tr].tolist())
ref_ix = [i for i in ac if S[i] not in tr_keys]; ref = X[ref_ix] @ w
acs = set(S[ac].tolist())
db_te_out = [j for j in db_te if ekey[j] not in acs]
p2_pos = float(np.mean([pct(v, ref) for v in EX[al_te] @ w])); p2_neg = float(np.mean([pct(v, ref) for v in EX[db_te_out] @ w]))
print(f"P1 AUC {auc:.4f} | P2 ref {len(ref_ix)} acaule gallery rows; held-out alba {len(al_te)} mean pct {p2_pos:.3f}; held-out db (not in gallery) {len(db_te_out)} mean pct {p2_neg:.3f}", flush=True)

# ---- transfer set T and Flickr null N
fr = json.load(open(ALBA / "meta/flickr_form_rows.json"))
TW = {"alba", "album", "var. alba", "var.alba", "var. album", "albescens"}
arm = collections.defaultdict(list)
for x in fr:
    k = (x["source_id"], x["binomial"])
    if x["binomial"] == "Cypripedium acaule" or k not in gkey: continue
    a = "T" if x["word"] in TW else ("semi" if "semi" in x["word"] else ("albociliatum" if "albociliatum" in x["word"] else "other"))
    arm[a].append(gkey[k])
arm = {a: sorted(set(v)) for a, v in arm.items()}
print("arms (gallery rows):", {a: len(v) for a, v in arm.items()}, "| words seen:", collections.Counter(x["word"] for x in fr), flush=True)
c = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
pat = re.compile(r"\b(semi[- ]?alba|semialba|alba|album|albus|albescens|albiflor\w*|f\.\s*alb\w*|var\.\s*alb\w*)\b", re.I)
src = collections.defaultdict(set); fl_null = set()
for sid, so, cap in c.execute("SELECT source_id, source, caption_raw FROM images"):
    src[sid].add(so)
    if so == "flickr" and cap and cap.strip() and not pat.search(cap.strip().splitlines()[0]): fl_null.add(sid)
fl_null = {s for s in fl_null if src[s] == {"flickr"}}
Tsp = sorted({B[i] for i in arm["T"]}); Tset = set(arm["T"]) | {i for a in arm for i in arm[a]}
N = sorted(i for b in Tsp for i in by[b] if S[i] in fl_null and i not in Tset)
print(f"T {len(arm['T'])} rows / {len(Tsp)} spp | N {len(N)} flickr non-form rows in those spp | flickr-only captioned sids {len(fl_null)}", flush=True)
if len(arm["T"]) < 20 or len(N) < 20: sys.exit("FAIL: transfer/null set smaller than usable")


# ---------------- STEP 4 lists
SPX = sorted(b for b, ix in by.items() if len(ix) >= 60)
need = {S[i] for b in SPX for i in by[b]}; paths = collections.defaultdict(set)
for sid, lp_ in c.execute("SELECT source_id, local_path FROM images WHERE local_path IS NOT NULL"):
    if sid in need: paths[sid].add(lp_)
IM = Path("/home/mjarnold/orchid-data/images"); r4 = np.random.default_rng(4); A_rows, B = [], {}; amb = 0
for b in SPX:
    ix = np.array(by[b]); s = X[ix] @ w; order = np.argsort(s); pct = np.empty(len(ix)); pct[order] = np.arange(len(ix)) / max(1, len(ix) - 1)
    good = [k for k in range(len(ix)) if len(paths.get(S[ix[k]], ())) == 1]; amb += len(ix) - len(good)
    mk = lambda k: {"id": S[ix[k]], "binomial": b, "path": str(IM / next(iter(paths[S[ix[k]]]))), "s": float(s[k]), "wpct": float(pct[k])}
    if len(good) < 15: continue
    A_rows += [mk(k) for k in r4.choice(good, 15, replace=False)]
    B[b] = [mk(k) for k in good if pct[k] >= 0.75]
json.dump({"A": A_rows, "B": B}, open(ALBA / "out/step4_list.json", "w"))
print(f"STEP4 lists: species {len(SPX)} -> A rows {len(A_rows)} ({len(A_rows)//15} spp) | B pool rows {sum(len(v) for v in B.values())} | ambiguous/no-path rows {amb}", flush=True)
