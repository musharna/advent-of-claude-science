"""Shared stats: rank AUC with ties, white direction, random-direction null percentile, observer split."""
import numpy as np
def auc(score, y):
    s = np.asarray(score, float); y = np.asarray(y).astype(bool); assert y.any() and (~y).any()
    order = np.argsort(s, kind="mergesort"); r = np.empty(len(s)); ss = s[order]; i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and ss[j + 1] == ss[i]: j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    n1, n0 = y.sum(), (~y).sum(); return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
def direction(E, y):
    w = E[y == 1].mean(0) - E[y == 0].mean(0); return w / np.linalg.norm(w)
def null_dirs(dim, n=200, seed=7):
    R = np.random.default_rng(seed).standard_normal((n, dim)); return R / np.linalg.norm(R, axis=1, keepdims=True)
def pct(x, null): return float(100 * np.mean(np.asarray(null) < x))
def observer_split(users, seed=20261204):
    u = np.unique(users); rng = np.random.default_rng(seed); rng.shuffle(u); A = set(u[: len(u) // 2])
    return np.array([x in A for x in users])
def boot_diff(a, b, y, n=1000, seed=3, strata=None):
    """stratified (by label, and strata if given) bootstrap CI of auc(a)-auc(b)"""
    rng = np.random.default_rng(seed); y = np.asarray(y); keys = y if strata is None else np.char.add(np.asarray(strata).astype(str), y.astype(str))
    groups = [np.flatnonzero(keys == k) for k in np.unique(keys)]; out = []
    for _ in range(n):
        idx = np.concatenate([rng.choice(g, len(g)) for g in groups]); out.append(auc(a[idx], y[idx]) - auc(b[idx], y[idx]))
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))
