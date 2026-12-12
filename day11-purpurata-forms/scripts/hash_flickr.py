"""dHash (U2's function, embed.py: thumbnail 384 px, 9x8 gray difference hash) + pHash (imagehash, 64-bit) for every
Flickr photo in the bulk dir (U2 + U2b downloads). Checks the recomputed dHash against data/emb_U2b.npz.
Usage: python3 scripts/hash_flickr.py data/confirm/flickr_hashes.npz"""

import glob
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
import imagehash
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(p):  # embed.py load(), unchanged
    im = Image.open(p).convert("RGB")
    if max(im.size) > 384:
        im.thumbnail((384, 384), Image.Resampling.BILINEAR)
    im.load()
    return im


def dhash(im):  # embed.py dhash(), unchanged
    a = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.BILINEAR), np.int16)
    return np.packbits((a[:, 1:] > a[:, :-1]).ravel())


def phash(im):
    return np.packbits(imagehash.phash(im, hash_size=8).hash.ravel())


if __name__ == "__main__":
    files = sorted(glob.glob("/mnt/c/advent-bulk/purpurata/*.jpg"))
    ids, D, Pm, bad = [], [], [], []
    for i, p in enumerate(files):
        try:
            im = load(p)
        except Exception as e:
            bad.append((p, repr(e)[:80]))
            continue
        ids.append(os.path.basename(p)[:-4])
        D.append(dhash(im))
        Pm.append(phash(im))
        if i % 1000 == 0:
            print(i, len(files), flush=True)
    ids, D, Pm = np.array(ids), np.stack(D), np.stack(Pm)
    E = np.load(f"{ROOT}/data/emb_U2b.npz")
    pos = {k: j for j, k in enumerate(ids)}
    m = [(pos[k], j) for j, k in enumerate(E["id"]) if k in pos and E["ok"][j]]
    same = sum(int((D[a] == E["dhash"][b]).all()) for a, b in m)
    print(
        f"hashed {len(ids)} files, unreadable {len(bad)} {bad[:3]}; dHash matches emb_U2b.npz for {same}/{len(m)}; "
        f"U2b ids without a file: {len(E['id']) - len(m)}"
    )
    np.savez(sys.argv[1], id=ids, dhash=D, phash=Pm)
