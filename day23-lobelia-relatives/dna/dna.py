"""DNA distances between species from two separate sets of plants (A, B). Outlines are never read here.
Each plant: 21-letter words seen 3+ times in the first 14 MB of read 1 (1 in 40 words kept, the same ones in every plant).
Distance: 1 - (share of words in common)^(1/21), averaged over plants. Output: dna.npz"""

import os, zlib, numpy as np
from concurrent.futures import ProcessPoolExecutor

K = 21
LUT = np.full(256, 4, np.uint64)
LUT[[65, 67, 71, 84]] = [0, 1, 2, 3]


def words(x, rev, n):
    w = {1: x & np.uint64(3)}
    for m in (1, 2, 4, 8):
        a, b = w[m][:-m], w[m][m:]
        w[2 * m] = (b << np.uint64(2 * m)) | a if rev else (a << np.uint64(2 * m)) | b
    a, b, e = w[16][:n], w[4][16 : 16 + n], w[1][20 : 20 + n]
    return (
        a | (b << np.uint64(32)) | (e << np.uint64(40))
        if rev
        else (a << np.uint64(10)) | (b << np.uint64(2)) | e
    )


def kmers(b):
    c = LUT[b]
    n = len(c) - K + 1
    bad = np.cumsum(np.concatenate([[0], c == 4]))
    ok = (bad[K:] - bad[:-K]) == 0
    return np.minimum(words(c, False, n), words(np.uint64(3) - (c & np.uint64(3)), True, n))[ok]


def sketch(run):
    p = f"fq/{run}.gz"
    if not os.path.exists(p):
        return run, None, 0
    L = zlib.decompressobj(31).decompress(open(p, "rb").read()).split(b"\n")[1:-4:4]
    out = []
    for i in range(0, len(L), 2000):
        h = kmers(np.frombuffer(b"N".join(L[i : i + 2000]), np.uint8))
        h = (h ^ (h >> np.uint64(23))) * np.uint64(0x9E3779B97F4A7C15)
        h ^= h >> np.uint64(29)
        out.append(h[h < np.uint64(2**64 // 40)])
    u, k = np.unique(np.concatenate(out), return_counts=True)
    return run, u[k >= 3], len(L)


if __name__ == "__main__":
    P = [l.rstrip("\n").split("\t") for l in open("plants.tsv")]
    with ProcessPoolExecutor(5) as ex:
        R = {r: (s, n) for r, s, n in ex.map(sketch, [p[0] for p in P])}
    for p in P:
        s, n = R[p[0]]
        if s is None or len(s) < 1000:
            print("few words:", p, None if s is None else len(s), n)
    P = [p for p in P if R[p[0]][0] is not None and len(R[p[0]][0]) >= 300]
    n = len(P)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i):
            a, b = R[P[i][0]][0], R[P[j][0]][0]
            c = len(np.intersect1d(a, b, True)) / min(len(a), len(b))
            D[i, j] = D[j, i] = 1 - max(c, 1e-4) ** (1 / K)
    sp = np.array([p[1] for p in P])
    g = np.array([p[2] for p in P])
    E = D + np.eye(n) * 9
    nn = E.argmin(1)
    two = np.array([(sp == s).sum() > 1 for s in sp])
    print(
        n,
        "plants,",
        len(set(sp)),
        "species; nearest plant is the same species in",
        int((sp[nn] == sp)[two].sum()),
        "of",
        int(two.sum()),
    )
    for i in np.where((sp[nn] != sp) & two)[0]:
        print("  miss", sp[i], P[i][0], "->", sp[nn[i]])
    S = list(dict.fromkeys(sp))
    A = np.full((len(S),) * 2, np.nan)
    B = A.copy()
    F = A.copy()
    for i, s in enumerate(S):
        for j, t in enumerate(S):
            if i == j:
                A[i, i] = B[i, i] = F[i, i] = 0
                continue
            for M, k in ((A, "A"), (B, "B")):
                x = D[np.ix_((sp == s) & (g == k), (sp == t) & (g == k))]
                if x.size:
                    M[i, j] = x.mean()
            F[i, j] = D[np.ix_(sp == s, sp == t)].mean()
    np.savez("dna.npz", species=S, A=A, B=B, all=F, D=D, sp=sp, run=[p[0] for p in P])
    from scipy.stats import spearmanr

    iu = np.triu_indices(len(S), 1)
    ok = ~np.isnan(A[iu]) & ~np.isnan(B[iu])
    print("A vs B distances: Spearman", round(spearmanr(A[iu][ok], B[iu][ok])[0], 3), "on", ok.sum(), "pairs")
    G = F + np.eye(len(S)) * 9
    for i, s in enumerate(S):
        o = G[i].argsort()[:3]
        print(f"{s:18s}", "  ".join(f"{S[j]} {G[i, j]:.4f}" for j in o))
