# Bootstrap as panel3 screen.py: resample taxa, then photos within each taxon; 2000 draws; ratios floor the denominator at 1e-9.
import numpy as np
rng = np.random.default_rng(0)


def groups(D, col):
    # role -> list of per-taxon arrays of the boolean column col
    return {r: [h[col].values for _, h in g.groupby("taxon")] for r, g in D.groupby("role")}


def draw(v, cols=1):
    # one resample of a role's taxa then photos; v is a list of (n_photos, cols) arrays; returns the column means
    pick = [v[i] for i in rng.integers(0, len(v), len(v))]
    return np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick]).mean(0)


def lo_ratio(num, den):
    return np.percentile(num / np.maximum(den, 1e-9), 2.5)
