# PREREG_cross.md: within-type vs cross-type transfer of the v4-recipe fix between animal mimicry and object
# masquerade, plus disguise-direction cosines. Inputs as fixed_v4.py. Output: cross_<model>.txt. Usage: python cross.py <model>
import signal, sys
import numpy as np, pandas as pd, torch
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3000)
torch.set_num_threads(8); rng = np.random.default_rng(0); M = sys.argv[1]
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel2"); from panel2 import PANEL2
D8 = "/home/mjarnold/advent-of-claude-science/day08-mimics"; P2D = "/home/mjarnold/advent-work/mimics/panel2"; P3D = "/home/mjarnold/advent-work/mimics/panel3"
sys.path.insert(0, P3D); from panel3 import PANEL3
ANIMAL = ["ant_spider", "clearwing", "coral_mimic"] + {"bioclip2": ["bee_moth", "wasp_beetle"],
          "clip_l14": ["bee_hoverfly", "bee_robberfly", "snake_caterpillar", "wasp_beetle", "wasp_moth"]}[M]
OBJECT = ["twig_stick", "twig_inchworm", "leaf_mantis", "dropping_spider"] + (["leaf_butterfly"] if M == "clip_l14" else [])
nz = lambda x: x / x.norm(dim=1, keepdim=True); adapt = lambda e, A: nz(e + e @ A); T_ = lambda a: torch.tensor(a, dtype=torch.float32)
WORD8 = {"ant_spider": ("ant", "spider"), "clearwing": ("wasp", "moth"), "orchid_mantis": ("flower", "mantis"),
         "dracula": ("mushroom", "orchid"), "coral_mimic": ("coral snake", "harmless snake"), "owl_butterfly": ("owl", "butterfly")}
P8 = pd.read_csv(f"{D8}/panel/photos.csv").rename(columns={"mimic": "system"}); Z8 = np.load(f"{D8}/panel/emb_{M}.npz")
pr8 = [str(p) for p in Z8["prompts"]]; i8 = lambda w: next(i for i, p in enumerate(pr8) if p.endswith(" " + w))
P8["pw"], P8["pt"] = [i8(WORD8[s][0]) for s in P8.system], [i8(WORD8[s][1]) for s in P8.system]
P2 = pd.read_csv(f"{P2D}/photos.csv"); Z2 = np.load(f"{P2D}/emb_{M}.npz"); sysi = {s: i for i, s in enumerate(PANEL2)}
off = len(pr8); P2["pw"], P2["pt"] = [off + 2 * sysi[s] for s in P2.system], [off + 2 * sysi[s] + 1 for s in P2.system]
P3 = pd.read_csv(f"{P3D}/photos.csv"); Z3 = np.load(f"{P3D}/emb_{M}.npz"); s3 = {s: i for i, s in enumerate(PANEL3)}; off3 = off + len(Z2["txt"])
P3["pw"], P3["pt"] = [off3 + 2 * s3[s] for s in P3.system], [off3 + 2 * s3[s] + 1 for s in P3.system]
P = pd.concat([P8, P2, P3], ignore_index=True); E = nz(T_(np.concatenate([Z8["img"], Z2["img"], Z3["img"]])))
T = nz(T_(np.concatenate([Z8["txt"], Z2["txt"], Z3["txt"]])))
keep = P.system.isin(ANIMAL + OBJECT).values
assert set(ANIMAL + OBJECT) <= set(P.system), set(ANIMAL + OBJECT) - set(P.system)
PR = torch.tensor(P[["pw", "pt"]].values); y = torch.tensor((P.role != "target").astype(int).values); grp = (P.system + "|" + P.role).values
V = np.load(f"emb_v3_{M}.npz", allow_pickle=True); KEEP = nz(T_(V["keep"]))


def train(mask):  # fixed_v4.py train(), unchanged
    torch.manual_seed(0); m = torch.tensor(mask); g = pd.Series(grp[mask]); w = T_((1.0 / g.map(g.value_counts())).values); w /= w.sum()
    A = torch.zeros(E.shape[1], E.shape[1], requires_grad=True); opt = torch.optim.Adam([A], lr=1e-3)
    for _ in range(300):
        lg = 100 * (adapt(E[m], A)[:, None, :] * T[PR[m]]).sum(-1)
        loss = (torch.nn.functional.cross_entropy(lg, y[m], reduction="none") * w).sum() + 1e-3 * (A ** 2).sum()
        loss = loss + 10.0 * (1 - (adapt(KEEP, A) * KEEP).sum(1)).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    return A.detach()


call = lambda idx, A: ((adapt(E[idx], A)[:, None, :] * T[PR[idx]]).sum(-1).argmax(1) == 0).numpy()
A0 = torch.zeros(E.shape[1], E.shape[1]); ins = lambda S: P.system.isin(S).values
cross = {"animal": train(ins(OBJECT)), "object": train(ins(ANIMAL))}  # adapter from the OTHER type
rows = []
for typ, S in (("animal", ANIMAL), ("object", OBJECT)):
    for s in S:
        A_w = train(ins([x for x in S if x != s])); ms = ins([s])
        for arm, A in (("before", A0), ("within", A_w), ("cross", cross[typ])):
            P.loc[ms, arm] = call(torch.tensor(np.where(ms)[0]), A)
        print(M, typ, s, flush=True)
D = P[ins(ANIMAL + OBJECT)].copy(); D["type"] = np.where(D.system.isin(ANIMAL), "animal", "object")
D[["file", "system", "role", "taxon", "type", "before", "within", "cross"]].to_csv(f"cross_calls_{M}.csv", index=False)
out = [f"{M}: animal {ANIMAL}; object {OBJECT}"]
for s, g in D.groupby("system"):
    r = g.groupby("role")[["before", "within", "cross"]].mean()
    out.append(f"  {g.type.iloc[0]:6s} {s:18s} mimic {r.before['mimic']:.2f} -> within {r.within['mimic']:.2f} / cross {r.cross['mimic']:.2f};"
               f" target {r.before['target']:.2f} -> {r.within['target']:.2f} / {r.cross['target']:.2f}")
mim = D[D.role == "mimic"]
for typ in ("animal", "object"):
    sysg = {s: [h for _, h in g.groupby("taxon")] for s, g in mim[mim.type == typ].groupby("system")}
    est = {arm: np.mean([g[arm].mean() / max(g.before.mean(), 1e-9) for s, g in mim[mim.type == typ].groupby("system")]) for arm in ("within", "cross")}
    bs = {"within": [], "cross": []}
    for _ in range(2000):
        rs = {arm: [] for arm in bs}
        for s, tx in sysg.items():
            b = pd.concat([tx[i] for i in rng.integers(0, len(tx), len(tx))])
            for arm in bs:
                rs[arm].append(b[arm].mean() / max(b.before.mean(), 1e-9))
        for arm in bs:
            bs[arm].append(np.mean(rs[arm]))
    ci = {arm: np.percentile(bs[arm], [2.5, 97.5]) for arm in bs}
    gate = ci["within"][1] < 0.75
    verdict = ("shared route" if ci["cross"][1] < 0.75 else "separate routes" if ci["cross"][0] > 0.9 else "unclear") if gate else "not read (within-type gate failed)"
    out.append(f"  {typ} tested: after/before within {est['within']:.2f} [{ci['within'][0]:.2f}, {ci['within'][1]:.2f}]"
               f" (gate {'PASS' if gate else 'FAIL'}); cross {est['cross']:.2f} [{ci['cross'][0]:.2f}, {ci['cross'][1]:.2f}] -> {verdict}")
# disguise directions: mean mimic minus mean relative embedding; split-half reliability on the diagonal
Sall = ANIMAL + OBJECT; En = E.numpy()
def dirv(idx_m, idx_r):
    d = En[idx_m].mean(0) - En[idx_r].mean(0); return d / np.linalg.norm(d)
dv = {s: dirv(np.where(ins([s]) & (P.role == "mimic").values)[0], np.where(ins([s]) & (P.role == "relative").values)[0]) for s in Sall}
rel = {}
for s in Sall:
    im, ir = np.where(ins([s]) & (P.role == "mimic").values)[0], np.where(ins([s]) & (P.role == "relative").values)[0]
    cs = []
    for _ in range(50):
        a, b = rng.permutation(im), rng.permutation(ir)
        cs.append(dirv(a[: len(a) // 2], b[: len(b) // 2]) @ dirv(a[len(a) // 2:], b[len(b) // 2:]))
    rel[s] = np.mean(cs)
cos = lambda S1, S2: np.mean([dv[a] @ dv[b] for a in S1 for b in S2 if a != b])
out.append(f"  directions: split-half within system {np.mean(list(rel.values())):.2f}; animal-animal {cos(ANIMAL, ANIMAL):.2f};"
           f" object-object {cos(OBJECT, OBJECT):.2f}; animal-object {cos(ANIMAL, OBJECT):.2f}")
print("\n".join(out)); open(f"cross_{M}.txt", "w").write("\n".join(out) + "\n")
