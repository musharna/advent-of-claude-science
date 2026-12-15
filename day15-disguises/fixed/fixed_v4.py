# Mimic-fixed v4 (PREREG_v4.md) for one model: v3 recipe trained on Day 8 x6 + panel2 fooled + panel3 (masquerade) fooled.
# Tests: 5-fold photo CV, leave-one-masquerade-system-out, rare-species shards 7-8, untrained panel3 systems, hoverflies,
# Limenitis. Output: adapter_v4_<model>.pt, v4_<model>.txt. Usage: python fixed_v4.py <model>
import signal, sys
import numpy as np, pandas as pd, torch
from sklearn.model_selection import StratifiedKFold
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
torch.set_num_threads(8); rng = np.random.default_rng(0); M = sys.argv[1]
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel2"); from panel2 import PANEL2
FOOLED = {"bioclip2": ["bee_moth", "wasp_beetle"],
          "clip_l14": ["bee_hoverfly", "bee_robberfly", "leaf_butterfly", "snake_caterpillar", "wasp_beetle", "wasp_moth"]}[M]
D8 = "/home/mjarnold/advent-of-claude-science/day08-mimics"; P2D = "/home/mjarnold/advent-work/mimics/panel2"; P3D = "/home/mjarnold/advent-work/mimics/panel3"
sys.path.insert(0, P3D); from panel3 import PANEL3
NEW = ["twig_stick", "twig_inchworm", "leaf_mantis", "dropping_spider"]
nz = lambda x: x / x.norm(dim=1, keepdim=True); adapt = lambda e, A: nz(e + e @ A); T_ = lambda a: torch.tensor(a, dtype=torch.float32)
WORD8 = {"ant_spider": ("ant", "spider"), "clearwing": ("wasp", "moth"), "orchid_mantis": ("flower", "mantis"),
         "dracula": ("mushroom", "orchid"), "coral_mimic": ("coral snake", "harmless snake"), "owl_butterfly": ("owl", "butterfly")}
P8 = pd.read_csv(f"{D8}/panel/photos.csv").rename(columns={"mimic": "system"}); Z8 = np.load(f"{D8}/panel/emb_{M}.npz")
pr8 = [str(p) for p in Z8["prompts"]]; i8 = lambda w: next(i for i, p in enumerate(pr8) if p.endswith(" " + w))
P8["pw"], P8["pt"] = [i8(WORD8[s][0]) for s in P8.system], [i8(WORD8[s][1]) for s in P8.system]
P2 = pd.read_csv(f"{P2D}/photos.csv"); Z2 = np.load(f"{P2D}/emb_{M}.npz"); sysi = {s: i for i, s in enumerate(PANEL2)}
off = len(pr8); P2["pw"], P2["pt"] = [off + 2 * sysi[s] for s in P2.system], [off + 2 * sysi[s] + 1 for s in P2.system]
P2["file"] = P2D + "/" + P2.file
m2 = P2.system.isin(FOOLED).values
P3 = pd.read_csv(f"{P3D}/photos.csv"); Z3 = np.load(f"{P3D}/emb_{M}.npz"); s3 = {s: i for i, s in enumerate(PANEL3)}; off3 = off + len(Z2["txt"])
P3["pw"], P3["pt"] = [off3 + 2 * s3[s] for s in P3.system], [off3 + 2 * s3[s] + 1 for s in P3.system]; P3["file"] = P3D + "/" + P3.file
m3 = P3.system.isin(NEW).values
P = pd.concat([P8, P2[m2], P3[m3]], ignore_index=True); E = nz(T_(np.concatenate([Z8["img"], Z2["img"][m2], Z3["img"][m3]])))
T = nz(T_(np.concatenate([Z8["txt"], Z2["txt"], Z3["txt"]])))
PR = torch.tensor(P[["pw", "pt"]].values); y = torch.tensor((P.role != "target").astype(int).values); grp = (P.system + "|" + P.role).values
V = np.load(f"emb_v3_{M}.npz", allow_pickle=True); KEEP = nz(T_(V["keep"]))


def train(mask):
    torch.manual_seed(0); m = torch.tensor(mask); g = pd.Series(grp[mask]); w = T_((1.0 / g.map(g.value_counts())).values); w /= w.sum()
    A = torch.zeros(E.shape[1], E.shape[1], requires_grad=True); opt = torch.optim.Adam([A], lr=1e-3)
    for _ in range(300):
        lg = 100 * (adapt(E[m], A)[:, None, :] * T[PR[m]]).sum(-1)
        loss = (torch.nn.functional.cross_entropy(lg, y[m], reduction="none") * w).sum() + 1e-3 * (A ** 2).sum()
        loss = loss + 10.0 * (1 - (adapt(KEEP, A) * KEEP).sum(1)).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return A.detach()


call = lambda idx, A: ((adapt(E[idx], A)[:, None, :] * T[PR[idx]]).sum(-1).argmax(1) == 0).numpy()
A0 = torch.zeros(E.shape[1], E.shape[1]); allm = np.ones(len(P), bool); out = [f"{M} v4: trained on Day 8 x6 + {FOOLED} + {NEW}"]
P["zero"] = call(torch.tensor(allm), A0); P["cv"] = False
for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(P, grp):
    mt = np.zeros(len(P), bool); mt[tr] = True; P.loc[te, "cv"] = call(torch.tensor(te), train(mt))
P["loso"] = np.nan
for s in NEW:
    ms = (P.system == s).values; P.loc[ms, "loso"] = call(torch.tensor(np.where(ms)[0]), train(~ms))
P[["file", "system", "role", "taxon", "zero", "cv", "loso"]].to_csv(f"v4_calls_{M}.csv", index=False)
for s, g in P.groupby("system"):
    r = g.groupby("role")[["zero", "cv", "loso"]].mean()
    line = f"  {s:18s} mimic {r.zero['mimic']:.2f} -> cv {r.cv['mimic']:.2f}" + (f" / loso {r.loso['mimic']:.2f}" if s in NEW else "") + \
           f"; target {r.zero['target']:.2f} -> cv {r.cv['target']:.2f}" + (f" / loso {r.loso['target']:.2f}" if s in NEW else "")
    if s in NEW:
        tx = [h for _, h in g[g.role == "mimic"].groupby("taxon")]; bs = []
        for _ in range(2000):
            b = pd.concat([t.sample(len(t), replace=True, random_state=int(rng.integers(1e9))) for t in (tx[i] for i in rng.integers(0, len(tx), len(tx)))])
            bs.append(b.cv.mean() / max(b.zero.mean(), 1e-9))
        line += f" | ratio CI up {np.percentile(bs, 97.5):.2f} -> {'PASS' if np.percentile(bs, 97.5) < 0.5 and r.cv['target'] >= r.zero['target'] - 0.05 else 'FAIL'}"
    out.append(line)
A = train(allm); torch.save({"A": A, "systems": list(WORD8) + FOOLED + NEW, "note": f"{M} image embedding e -> normalize(e + e @ A)"}, f"adapter_v4_{M}.pt")
E3, w3 = nz(T_(Z3["img"][~m3])), P3[~m3].reset_index(drop=True)
pr3 = torch.tensor(w3[["pw", "pt"]].values)
for k, AA in (("zero", A0), ("v4", A)):
    w3[k] = ((adapt(E3, AA)[:, None, :] * T[pr3]).sum(-1).argmax(1) == 0).numpy()
for s, g in w3.groupby("system"):
    r = g.groupby("role")[["zero", "v4"]].mean()
    out.append(f"  untrained {s:18s} mimic {r.zero['mimic']:.2f} -> {r.v4['mimic']:.2f}; relative {r.zero['relative']:.2f} -> {r.v4['relative']:.2f}; target {r.zero['target']:.2f} -> {r.v4['target']:.2f}")
V4 = np.load(f"emb_v4_{M}.npz", allow_pickle=True)
names = list(V["names"]); lab = np.array([names.index(s) for s in V4["test_names"]]); TE = nz(T_(V4["test"]))
for tn in ("txt_sci", "txt_tax"):
    TT = T_(V[tn]); a0 = ((TE @ TT.T).argmax(1).numpy() == lab).astype(float); a1 = ((adapt(TE, A) @ TT.T).argmax(1).numpy() == lab).astype(float)
    d = [(a0[i] - a1[i]).mean() for i in (rng.integers(0, len(lab), len(lab)) for _ in range(2000))]; hi = np.percentile(d, 97.5)
    out.append(f"  rare shards 7-8 ({tn}, {len(lab)}): zero {a0.mean():.3f} -> v4 {a1.mean():.3f}; drop CI {np.percentile(d, 2.5):+.3f} to {hi:+.3f} -> {'PASS' if hi < 0.01 else 'FAIL'}")
H = pd.read_csv(f"{D8}/hoverflies/photos.csv"); HZ = np.load(f"{D8}/hoverflies/emb_{M}.npz"); HE, HT = nz(T_(HZ["img"])), nz(T_(HZ["txt"]))
kp = (H.groupby("taxon").file.transform("size") >= 15).values
for k, AA in (("zero", A0), ("v4", A)):
    g = H.assign(c=((adapt(HE, AA) @ HT.T).argmax(1) == 1).numpy())[kp].groupby("group").c.mean()
    out.append(f"  hoverflies {k}: 'wasp' wasps {g['wasp']:.2f}, wasp-mimic hoverflies {g['wasp_mimic']:.2f}, flies {g['fly']:.2f}")
grpL = {"Limenitis_archippus": "viceroy", "Limenitis_arthemis_astyanax": "red-spotted purple", "Limenitis_arthemis_arthemis": "white admiral"}
LE, LT = nz(T_(V["lim"])), nz(T_(V["lim_txt"])); lf = [str(f).split("/")[-2] for f in V["lim_files"]]
for k, AA in (("zero", A0), ("v4", A)):
    top = (adapt(LE, AA) @ LT.T).argmax(1).numpy()
    out.append(f"  limenitis {k}: viceroy called monarch {np.mean([t == 1 for t, f in zip(top, lf) if f == 'Limenitis_archippus']):.2f}, "
               f"red-spotted purple called pipevine {np.mean([t == 0 for t, f in zip(top, lf) if f == 'Limenitis_arthemis_astyanax']):.2f}, "
               f"monarchs called monarch {np.mean([t == 1 for t, f in zip(top, lf) if f == 'Danaus_plexippus']):.2f}")
print("\n".join(out)); open(f"v4_{M}.txt", "w").write("\n".join(out) + "\n")
