"""C. intermedia color, coerulea vs alba: OrchidCLIP against the flower-pixel color SVM when both pick only between the
two tested names, (a) from the models trained on all 6 names, (b) refit on the two. Post hoc; plant bootstrap, 4,000.
Cwd = working-data dir (embeddings not shipped). Usage: python two_choice.py <dir with fg_feats.npz>"""
import sys

OUT = sys.argv[1]
sys.argv = ["x", "data/emb_confirm.npz"]
exec(open("scripts/score_confirm.py").read().split("src = np.array")[0])  # data, fit(), ba()
from sklearn.svm import SVC

ax, ev = "icolor", ["alba", "coerulea"]
tr = np.array(RB["primary"][ax]["_idx"])
ytr = np.array([man[i][ax] for i in tr])
te = np.array([i for i, r in enumerate(C) if r["in_confirm"] == "1" and r["taxon"] == "intermedia" and r[ax] in ev])
yte = np.array([C[i][ax] for i in te])
plant = np.array([C[i]["plant_id"] for i in te])
Z = np.load(f"{OUT}/fg_feats.npz")
ftr, fte = dict(zip(Z["tr_i"].tolist(), Z["tr"])), dict(zip(Z["te_i"].tolist(), Z["te"]))
Xtr, Xte = (np.sqrt(np.stack([f[int(i)] for i in idx])) for f, idx in ((ftr, tr), (fte, te)))


def clip(X, y, g, Xt):
    """Calls among all trained names, and among ev only (highest decision score)."""
    fn, _ = fit(X, y, g)
    c = dict(zip(fn.__code__.co_freevars, [x.cell_contents for x in fn.__closure__]))
    if len(c["m"].classes_) == 2:
        return fn(Xt), fn(Xt)
    score = c["m"].decision_function(c["pca"].transform(c["sc"].transform(Xt)))
    return fn(Xt), np.array(ev)[score[:, [list(c["m"].classes_).index(k) for k in ev]].argmax(1)]


def color(X, y, Xt):
    """Same two calls for the SVM; among ev only = its own alba-vs-coerulea pair classifier."""
    m = SVC(C=10, gamma="scale", class_weight="balanced", decision_function_shape="ovo").fit(X, y)
    if len(m.classes_) == 2:
        return m.predict(Xt), m.predict(Xt)
    pairs = [(a, b) for i, a in enumerate(m.classes_) for b in m.classes_[i + 1 :]]
    k = pairs.index(tuple(ev))
    return m.predict(Xt), np.where(m.decision_function(Xt)[:, k] > 0, *ev)


def ci(p, q):
    rng, ids, d = np.random.default_rng(1), np.unique(plant), []
    for _ in range(4000):
        w = np.concatenate([np.where(plant == u)[0] for u in rng.choice(ids, len(ids))])
        if len(set(yte[w])) == 2:
            d.append(ba(yte[w], p[w], ev) - ba(yte[w], q[w], ev))
    return [round(float(x), 3) for x in np.percentile(d, [2.5, 97.5])]


X = E["orchidclip"][tr], EC["orchidclip"][te]
a, a2 = clip(X[0], ytr, G[tr], X[1])
b, b2 = color(Xtr, ytr, Xte)
k = np.isin(ytr, ev)
a3, b3 = clip(X[0][k], ytr[k], G[tr][k], X[1])[0], color(Xtr[k], ytr[k], Xte)[0]
out = {"photos": {c: int((yte == c).sum()) for c in ev}, "plants": len(set(plant))}
for name, p, q in (("all six names offered", a, b), ("two names offered", a2, b2), ("refit on the two names", a3, b3)):
    out[name] = dict(orchidclip=round(ba(yte, p, ev), 3), color_svm=round(ba(yte, q, ev), 3), gain_ci=ci(p, q), orchidclip_right=int((p == yte).sum()))
print(json.dumps(out, indent=1))
json.dump(out, open(f"{OUT}/two_choice.json", "w"), indent=1)
