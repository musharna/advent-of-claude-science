"""(4b) Calibrate the cosine scale: cosine of true duplicates (Flickr pairs with dHash Hamming <= 6) vs AOS->Flickr NN,
and dHash distance of each AOS photo's top-5 cosine neighbors; gap between 1st and 2nd NN."""
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(600)
import numpy as np
sys.path.insert(0, "/home/mjarnold/advent-work/purpurata-forms/transfer/one_coerulea/audit")
from core import *
dF = np.unpackbits(z["dhash"].astype(np.uint8), axis=1); dA_all = np.unpackbits(zf["dhash"].astype(np.uint8), axis=1)
dA = dA_all[[row[p["id"]] for p in P]]
print("dhash bits", dF.shape[1])
# true-duplicate cosine reference within Flickr (first 4000 photos to bound cost)
n = 4000; Hm = (dF[:n, None, :] != dF[None, :n, :]).sum(2); np.fill_diagonal(Hm, 99)
ii, jj = np.where(np.triu(Hm <= 6)); cs = (E[ii] * E[jj]).sum(1)
print(f"Flickr pairs dHash<=6: {len(ii)}, cosine quantiles 5/50/95%", np.round(np.quantile(cs, [.05, .5, .95]), 3))
rows = sorted({r for p in PL for r in p["rows"]})
C = EA[rows] @ E.T; o = np.argsort(-C, 1)[:, :5]
ham = np.array([[(dA[r] != dF[j]).sum() for j in o[k]] for k, r in enumerate(rows)])
print("AOS->Flickr top-5 NN dHash Hamming: min over all", ham.min(), "; count with any <=10:", (ham <= 10).any(1).sum())
gap = C[np.arange(len(rows)), o[:, 0]] - C[np.arange(len(rows)), o[:, 1]]
print("1st-2nd NN cosine gap quantiles 50/99/max", np.round(np.quantile(gap, [.5, .99, 1]), 4))
