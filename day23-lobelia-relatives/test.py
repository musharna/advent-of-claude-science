"""Do Lobelia species that are close by DNA have similar outlines?
Inputs: shape/candidates.npz (outline distances), dna/dna.npz (DNA distances), heights.csv,
heights_published.tsv. Output: result.json
Run: python test.py          the real test
     python test.py planted  the same code on invented shapes with and without a planted link"""

import csv, json, sys, numpy as np
from scipy.cluster.hierarchy import linkage, cophenet
from scipy.spatial.distance import squareform

HYBRID = "rogersii"


def tree_cov(d):
    """shared ancestry between species, from an average-linkage tree of the DNA distances"""
    t = squareform(cophenet(linkage(squareform(d, checks=False), "average")))
    C = 1 - t / t.max()
    np.fill_diagonal(C, 1)
    return C


def coords(D):
    """coordinates whose squared distances are 2D (D = 1 - cosine) or D^2 (plain distance), from the matrix given as squared distances"""
    n = len(D)
    J = np.eye(n) - 1 / n
    w, v = np.linalg.eigh(-J @ D @ J / 2)
    k = w > 1e-9 * w.max()
    return v[:, k] * np.sqrt(w[k])


def species_mean(X, sp, S):
    return np.array([X[sp == s].mean(0) for s in S])


def K(Y, C, Ci):
    n = len(C)
    o = np.ones(n)
    a = Ci @ o / (o @ Ci @ o)
    R = Y - a @ Y
    return (
        (R**2).sum()
        / np.einsum("ij,ik,jk", Ci, R, R)
        / ((np.trace(C) - n / (o @ Ci @ o)) / (n - 1))
    )


def ktest(Y, d, nperm=19999, seed=23):
    C = tree_cov(d)
    Ci = np.linalg.inv(C + 1e-9 * np.eye(len(C)))
    k = K(Y, C, Ci)
    rng = np.random.default_rng(seed)
    n = len(C)
    o = np.ones(n)
    a = Ci @ o / (o @ Ci @ o)
    G = Y @ Y.T
    nul = []
    for _ in range(nperm):  # same K from the inner products, faster
        p = rng.permutation(n)
        g = G[np.ix_(p, p)]
        ga = g @ a
        c = g - ga[:, None] - ga[None] + a @ ga
        nul.append(np.trace(c) / (Ci * c).sum())
    s = (np.trace(C) - n / (o @ Ci @ o)) / (n - 1)
    nul = np.array(nul) / s
    return dict(
        K=round(float(k), 3),
        chance=round(float(np.median(nul)), 3),
        p=float((1 + (nul >= k - 1e-12).sum()) / (nperm + 1)),
        species=n,
    )


def closest(e, d, S):
    n = len(S)
    e = e + np.eye(n) * 99
    g = d + np.eye(n) * 99
    out = {}
    for i in range(n):
        j = g[i].argmin()
        out[S[i]] = dict(
            relative=S[j], place=int((e[i] < e[i, j]).sum()) + 1, lookalike=S[int(e[i].argmin())]
        )
    return out


def sheet_heights():
    """mean log height of each species' outlines"""
    h = {}
    for r in csv.DictReader(open("heights.csv")):
        h.setdefault(r["species"], []).append(np.log(float(r["height_cm"])))
    return {s: np.mean(v) for s, v in h.items()}


def flora_heights():
    """middle (geometric mean) of the lowest and highest height in McVaugh 1943, where both are given"""
    return {
        r["species"]: (np.log(float(r["low_cm"])) + np.log(float(r["high_cm"]))) / 2
        for r in csv.DictReader(open("heights_published.tsv"), delimiter="\t")
        if "[MAIN]" in r["source"] and r["low_cm"] and r["high_cm"]
    }


def leave_one_out(f, S):
    p = {s: f([t for t in S if t != s])["p"] for s in S}
    return dict(
        p_min=min(p.values()),
        p_max=max(p.values()),
        at_or_below_05=sum(v <= 0.05 for v in p.values()),
        of=len(p),
        worst=max(p, key=p.get),
    )


def dist(Y):
    return np.sqrt(np.clip(((Y[:, None] - Y[None]) ** 2).sum(-1), 0, None))


def main():
    z = np.load("shape/candidates.npz")
    q = np.load("dna/dna.npz")
    sp = z["sp"]
    T = list(q["species"])
    X = {
        "image network": coords(2 * z["image_network"]),
        "six traits": coords(z["six_traits"] ** 2),
    }
    S = [s for s in T if s in set(sp) and s != HYBRID]
    r = {}

    def sub(M, U):
        ix = [T.index(s) for s in U]
        return M[np.ix_(ix, ix)]

    r["primary"] = ktest(species_mean(X["image network"], sp, S), sub(q["all"], S), 99999)
    r["six traits"] = ktest(species_mean(X["six traits"], sp, S), sub(q["all"], S))
    for g in "AB":
        U = [s for s in S if np.isfinite(sub(q[g], S)[S.index(s)]).sum() > 1]
        r["plants " + g] = ktest(species_mean(X["image network"], sp, U), sub(q[g], U))
    r["with the hybrid"] = ktest(
        species_mean(X["image network"], sp, S + [HYBRID]), sub(q["all"], S + [HYBRID])
    )
    r["leave one species out"] = leave_one_out(
        lambda U: ktest(species_mean(X["image network"], sp, U), sub(q["all"], U), 1999), S
    )
    H, F = sheet_heights(), flora_heights()

    def height(h, U, n=19999):
        return ktest(np.array([[h[s]] for s in U]), sub(q["all"], U), n)

    r["height on the sheets"] = height(H, S)
    r["height on the sheets, leave one species out"] = leave_one_out(
        lambda U: height(H, U, 1999), S
    )
    r["height in McVaugh 1943"] = height(F, [s for s in S if s in F])
    e = dist(species_mean(X["image network"], sp, S))
    c = closest(e, sub(q["all"], S), S)
    r["closest relative"] = c
    n = len(S)
    r["closest relative is the closest outline"] = [sum(v["place"] == 1 for v in c.values()), n]
    r["mean place"] = [round(float(np.mean([v["place"] for v in c.values()])), 2), "chance", n / 2]
    json.dump(r, open("result.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != "closest relative"}, indent=1))
    for s, v in c.items():
        print(
            f"{s:18s} closest by DNA {v['relative']:18s} place {v['place']:2d} of {n - 1}   closest outline {v['lookalike']}"
        )


def planted():
    q = np.load("dna/dna.npz")
    T = [s for s in q["species"] if s != HYBRID]
    ix = [list(q["species"]).index(s) for s in T]
    d = q["all"][np.ix_(ix, ix)]
    n = len(T)
    C = tree_cov(d)
    L = np.linalg.cholesky(C + 1e-9 * np.eye(n))
    rng = np.random.default_rng(1)
    for lam in (0, 0.3, 0.5, 0.7, 1):
        R = [
            ktest(
                np.sqrt(lam) * L @ rng.standard_normal((n, 12))
                + np.sqrt(1 - lam) * rng.standard_normal((n, 12)),
                d,
                199,
                i,
            )
            for i in range(200)
        ]
        print(
            f"planted share {lam:.1f}: mean K {np.mean([x['K'] for x in R]):.2f}, found {np.mean([x['p'] <= 0.05 for x in R]):.2f}  ({n} species)"
        )


if __name__ == "__main__":
    planted() if "planted" in sys.argv else main()
