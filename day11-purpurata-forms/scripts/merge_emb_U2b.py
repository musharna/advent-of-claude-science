"""Concatenate U2 embeddings (data/emb.npz, unchanged) with the new-photo embeddings in manifest_U2b order.
Usage: python3 scripts/merge_emb_U2b.py data/emb.npz data/emb_U2b_new.npz data/manifest_U2b.csv data/emb_U2b.npz"""

import csv
import sys

import numpy as np

A, B = np.load(sys.argv[1]), np.load(sys.argv[2])
ids = [r["id"] for r in csv.DictReader(open(sys.argv[3]))]
assert list(A["id"]) + list(B["id"]) == ids, "order mismatch"
np.savez(sys.argv[4], **{k: np.concatenate([A[k], B[k]]) for k in A.files})
print("merged", len(ids), {k: np.concatenate([A[k], B[k]]).shape for k in A.files})
