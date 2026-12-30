"""Pieces for the Day 23 video: one upright outline per species, the DNA tree, each species' closest relative and closest outline.
In: ../shape, ../dna/dna.npz, ../result.json, ../heights.csv. Out: pieces.npz, tree.json"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.cluster.hierarchy import linkage, dendrogram, optimal_leaf_ordering, to_tree
from scipy.spatial.distance import squareform
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'shape')); sys.path.insert(0, os.path.join(HERE, '..'))
from load import load
from test import sheet_heights
os.chdir(os.path.join(HERE, '..')); cm = {s: round(float(np.exp(h)), 1) for s, h in sheet_heights().items()}; os.chdir(HERE)
q = np.load('../dna/dna.npz'); R = json.load(open('../result.json')); T = list(q['species']); S = [s for s in T if s != 'rogersii']; ix = [T.index(s) for s in S]; d = q['all'][np.ix_(ix, ix)]
v = squareform(d, checks=False); Z = optimal_leaf_ordering(linkage(v, 'average'), v); order = [S[i] for i in dendrogram(Z, no_plot=True)['leaves']]
def walk(t):
    if t.is_leaf(): return dict(leaf=S[t.id])
    return dict(h=float(t.dist), kids=[walk(t.left), walk(t.right)])
def leaves(t): return [t['leaf']] if 'leaf' in t else sum((leaves(k) for k in t['kids']), [])
def smallest(t, want):
    """species on the smallest branch that holds all of want"""
    for k in t.get('kids', []):
        if want <= set(leaves(k)): return smallest(k, want)
    return leaves(t)
tree = walk(to_tree(Z)); tall = set(smallest(tree, {'siphilitica', 'brevifolia'}))                      # the branch picked after seeing the heights
json.dump(dict(order=order, tree=tree, top=float(Z[-1, 2]), closest=R['closest relative'], cm={s: cm[s] for s in order}, branch=[s for s in order if s in tall]), open('tree.json', 'w'), indent=1)
P = {}
for n, sp, m, _ in load():
    if sp in P: continue                                  # first outline of each species
    H = 1000; s = H / m.shape[0]; im = Image.fromarray(m.astype(np.uint8) * 255).resize((max(int(m.shape[1] * s), 1), H), Image.LANCZOS); a = np.asarray(im)
    ys, xs = np.where(a > 100); bx = np.median(xs[ys > H * .97]); tx = np.median(xs[ys < H * .03]); ang = np.degrees(np.arctan2(tx - bx, H))
    pad = Image.new('L', (im.width + 900, H + 700)); pad.paste(im, (450, 350)); r = np.asarray(pad.rotate(ang, Image.BICUBIC, center=(450 + bx, 350 + H)))
    ys, xs = np.where(r > 60); r = r[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; b = np.median(np.where(r[-25:] > 100)[1])
    P[sp] = r; P[sp + '_base'] = np.array([b, r.shape[0]]); print(f'{sp:18s} lean {ang:5.1f}  {r.shape}')
np.savez_compressed('pieces.npz', **P); print(order)
