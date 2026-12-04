"""Read-only: flickr rows whose caption first line names an alba-type / semialba form; how many are embedded gallery rows."""
import sqlite3, re, sys, signal, collections, numpy as np
signal.signal(signal.SIGALRM, lambda *_: sys.exit("aborting: walltime guard")); signal.alarm(240)
c = sqlite3.connect("file:/home/mjarnold/orchid-data/orchid_images.db?mode=ro", uri=True)
cols = [r[1] for r in c.execute("PRAGMA table_info(images)")]
print("has caption_raw", "caption_raw" in cols, "| id col", [x for x in cols if x in ("source_id", "id", "image_id")][:3])
rows = c.execute("SELECT source_id, species, caption_raw FROM images WHERE caption_raw IS NOT NULL AND caption_raw != ''").fetchall()
pat = re.compile(r"\b(semi[- ]?alba|semialba|alba|album|albus|albescens|albiflor\w*|f\.\s*alb\w*|var\.\s*alb\w*)\b", re.I)
hit = []
for sid, sp, cap in rows:
    first = cap.strip().splitlines()[0] if cap else ""
    m = pat.search(first)
    if m: hit.append((sid, sp, m.group(1).lower()))
A = dict(np.load("/home/mjarnold/collect/covfix/arch_v9c_full/index.npz"))
g = A["kind"] == "gal"; s2b = collections.defaultdict(set)
for sid, b_ in zip(A["source_id"][g].tolist(), A["binomial"][g].tolist()): s2b[sid].add(b_)
emb = []
for sid, sp, t in hit:  # binomial from the archive; drop hits where the matched word is the species epithet itself (Diuris alba)
    for b_ in s2b.get(sid, ()):
        if not re.search(r"\b" + re.escape(t) + r"\b", b_, re.I): emb.append((sid, b_, t))
k = lambda t: "semialba" if "semi" in t else "alba-type"
print("caption rows", len(rows), "| form hits", len(hit), collections.Counter(k(h[2]) for h in hit), "| embedded gallery rows", len(emb), collections.Counter(k(h[2]) for h in emb))
import json; json.dump([{"source_id": x, "binomial": y, "word": t} for x, y, t in emb], open("/home/mjarnold/collect/alba_2026-11/meta/flickr_form_rows.json", "w"))
print("species with embedded hits", len({h[1] for h in emb}), collections.Counter(h[1] for h in emb).most_common(12))
