"""Audit day11: (0) positive control = reproduce published lipcolor BA (.757 OrchidCLIP, .379 hist);
(1) fairer color baseline: HSV histogram over flower pixels only (drop dark backdrop + green foliage), whole crop + center box;
(2) easy-vs-hard class split from the same predictions. Run with cwd = working-data dir (read only).
Usage: python fair_color.py OUTDIR"""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
OUT = sys.argv[1]
sys.argv = ["x", "data/emb_confirm.npz"]
src = open("scripts/score_confirm.py").read()
exec(src.split("src = np.array")[0])
signal.alarm(560)
import json, collections
from multiprocessing import Pool
from PIL import Image

def load(p):
    im = Image.open(p).convert("RGB")
    if max(im.size) > 384:
        im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    return im

def crop224(im):
    w, h = im.size; s = 224 / min(w, h)
    im = im.resize((max(224, round(w * s)), max(224, round(h * s))), Image.Resampling.BICUBIC)
    w, h = im.size; l, t = (w - 224) // 2, (h - 224) // 2
    return im.crop((l, t, l + 224, t + 224))

def fg_hist(p):  # frozen before any score: flower-pixel mask = V>=0.18 and not (green hue 65-170 deg with S>=0.2)
    hsv = np.asarray(crop224(load(p)).convert("HSV")).astype(np.int32)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    hdeg = H * 360 / 256
    m = (V >= 46) & ~((hdeg >= 65) & (hdeg <= 170) & (S >= 51))
    hb, sb, vb = H * 18 // 256, S * 4 // 256, V * 4 // 256
    code = hb * 16 + sb * 4 + vb
    def h(mask, n=288):
        c = np.bincount(code[mask].ravel(), minlength=n).astype(np.float32)
        return c / max(c.sum(), 1)
    cm = np.zeros_like(m); cm[56:168, 56:168] = True  # center box (lip usually near the flower center)
    return np.concatenate([h(m), h(m & cm), [m.mean(), (m & cm).sum() / cm.sum()]]).astype(np.float32)

res = {}
need = {}
for ax, sp in (("lipcolor", "purpurata"), ("icolor", "intermedia")):
    tr = np.array(RB["primary"][ax]["_idx"]); ytr = np.array([man[i][ax] for i in tr])
    RC = json.load(open("results/results_confirm.json"))["axes"][ax]; ev = RC["eval_classes"]
    te = np.array([i for i, r in enumerate(C) if r["in_confirm"] == "1" and r["taxon"] == sp and r[ax] in ev], int)
    assert len(te) == RC["n"]
    need[ax] = (tr, ytr, ev, te, RC)
trp = sorted({int(i) for ax in need for i in need[ax][0]}); tep = sorted({int(i) for ax in need for i in need[ax][3]})
with Pool(6) as pool:
    Ftr = dict(zip(trp, pool.map(fg_hist, [f"/mnt/c/advent-bulk/purpurata/{man[i]['id']}.jpg" for i in trp], chunksize=16)))
    Fte = dict(zip(tep, pool.map(fg_hist, [C[i]["path"] for i in tep], chunksize=8)))
print("features done", len(Ftr), len(Fte), flush=True)
np.savez(f"{OUT}/fg_feats.npz", tr_i=np.array(list(Ftr)), tr=np.stack(list(Ftr.values())), te_i=np.array(list(Fte)), te=np.stack(list(Fte.values())))
plant = np.array([r["plant_id"] for r in C]); src_ = np.array([r["source"] for r in C])
for ax, (tr, ytr, ev, te, RC) in need.items():
    yte, pte = np.array([C[i][ax] for i in te]), plant[te]
    P = {}
    for f in ("orchidclip", "hist_global"):
        P[f] = fit(E[f][tr], ytr, G[tr])[0](EC[f][te])
        got = {k: dict(collections.Counter(P[f][yte == k])) for k in ev}
        assert got == RC[f]["confusion"], (ax, f)  # positive control: exact published confusion
    Xtr = np.stack([Ftr[int(i)] for i in tr]); Xte = np.stack([Fte[int(i)] for i in te])
    fn, c = fit(Xtr, ytr, G[tr]); P["fg_hist"] = fn(Xte)
    from sklearn.ensemble import HistGradientBoostingClassifier
    P["fg_hist_hgb"] = HistGradientBoostingClassifier(class_weight="balanced", max_iter=300, learning_rate=0.05, random_state=0).fit(np.hstack([Xtr, E["hist_global"][tr]]), ytr).predict(np.hstack([Xte, EC["hist_global"][te]]))
    B = {f: boot((P[f] == yte).astype(float), yte, pte, ev) for f in P}
    o = {}
    for f in P:
        aos = src_[te] == "aos"
        o[f] = dict(ba=round(ba(yte, P[f], ev), 3), ci=[round(float(np.percentile(B[f], q)), 3) for q in (2.5, 97.5)],
                    aos=round(ba(yte[aos], P[f][aos], ev), 3), caob_si=round(ba(yte[~aos], P[f][~aos], [k for k in ev if np.any(yte[~aos] == k)]), 3),
                    per_class={k: round(float(np.mean(P[f][yte == k] == k)), 2) for k in ev}, conf_alba=dict(collections.Counter(P[f][yte == "alba"])))
    o["fg_hist"]["C"] = c
    d = B["orchidclip"] - B["fg_hist"]
    d2 = B["orchidclip"] - B["fg_hist_hgb"]; o["delta_orchidclip_vs_hgb"] = [round(o["orchidclip"]["ba"] - o["fg_hist_hgb"]["ba"], 3), round(float(np.percentile(d2, 2.5)), 3), round(float(np.percentile(d2, 97.5)), 3)]
    o["delta_orchidclip_vs_fg"] = [round(o["orchidclip"]["ba"] - o["fg_hist"]["ba"], 3), round(float(np.percentile(d, 2.5)), 3), round(float(np.percentile(d, 97.5)), 3)]
    if ax == "lipcolor":
        hard = ["roxo", "rubra", "sanguinea"]
        easy = [k for k in ev if k not in hard]
        for f in P:
            o[f]["ba_easy5"] = round(ba(yte, P[f], easy), 3); o[f]["ba_hard3"] = round(ba(yte, P[f], hard), 3)
            m = np.isin(yte, hard)
            # among hard-class photos, is the call one of the 3 hard names, and which?
            o[f]["hard_call_in_hard_set"] = round(float(np.isin(P[f][m], hard).mean()), 3)
    res[ax] = o
    print(ax, json.dumps(o), flush=True)
json.dump(res, open(f"{OUT}/fair_color.json", "w"), indent=1)
