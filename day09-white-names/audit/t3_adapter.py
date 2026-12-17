"""Test 3: PREREG I adapter's white gain over a range-plausible label set (contiguous-US >=10 obs).
Retrains the published held-out-species run (same seeds/settings); positive control = unmasked white gain .101, harm .065.
Run with cwd = day09 repo; argv[1] = out json, argv[2] = comma-separated folds
(folds 0 and 4 hold all 5 white species; one fold per run keeps each run under 10 min)."""
import json, signal, sys
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(590)
src = open("scripts/06_adapter.py").read().split("# controls")[0]
G = {"__name__": "audit"}
exec(src, G)
signal.alarm(590)  # 06 resets the alarm to 3600
for k in ("KEYS", "ATYP", "HARM", "ALL_A", "species", "fold", "train", "Xt", "Xh", "yh", "T", "NI", "names", "C0", "h0"):
    globals()[k] = G[k]
# The published run consumed RNG draws for the shuffled control before the main run; the folds are drawn before that,
# so fold assignment matches. torch seed state differs (A starts at zero, full-batch: training is deterministic).
L48 = json.load(open("/home/mjarnold/advent-work/audit-2026-12-16/day09-white-names/data/l48_counts.json"))
MASK = np.array([L48.get(n, 0) >= 10 for n in names])
def pred(X, A=None, mask=False):
    if A is not None:
        X = X + X @ A; X = X / np.linalg.norm(X, axis=1, keepdims=True)
    z = X @ T.T
    if mask: z[:, ~MASK] = -9
    return z.argmax(1)
WK = [k for k in KEYS if k[0] == "white"]
res = {m: {"before": {}, "after": {}} for m in ("orig", "mask")}
hb = {m: np.zeros(len(HARM)) for m in ("orig", "mask")}; ha = {m: np.zeros(len(HARM)) for m in ("orig", "mask")}
FOLDS = [int(v) for v in sys.argv[2].split(",")]
sel = np.zeros(len(HARM), bool)
for f in FOLDS:
    test_sp = {s for s in species if fold[s] == f}
    test_users = {r[1] for k, r in ALL_A if k[1] in test_sp} | {r[1] for r in HARM if r[2] in test_sp}
    tr = [(k, r) for k, r in ALL_A if k[1] not in test_sp and r[1] not in test_users]
    trn = [r for r in HARM if r[2] not in test_sp and r[1] not in test_users]
    A = train([r for _, r in tr], [NI[k[1]] for k, _ in tr], trn)
    idx = np.array([i for i, r in enumerate(HARM) if r[2] in test_sp]); sel[idx] = True
    for m in ("orig", "mask"):
        mk = m == "mask"
        for k in WK:
            if k[1] in test_sp:
                res[m]["before"][k[1]] = float((pred(Xt[k], None, mk) == NI[k[1]]).mean())
                res[m]["after"][k[1]] = float((pred(Xt[k], A, mk) == NI[k[1]]).mean())
        hb[m][idx] = pred(Xh[idx], None, mk) == yh[idx]
        ha[m][idx] = pred(Xh[idx], A, mk) == yh[idx]
    print("fold", f, flush=True)
out = {}
for m in ("orig", "mask"):
    b, a = res[m]["before"], res[m]["after"]
    out[m] = dict(white_before=round(np.mean(list(b.values())), 3), white_after=round(np.mean(list(a.values())), 3),
                  white_gain=round(np.mean([a[s] - b[s] for s in b]), 3), by_species={s: [round(b[s], 2), round(a[s], 2)] for s in b},
                  normal_before=round(float(hb[m][sel].mean()), 4), normal_after=round(float(ha[m][sel].mean()), 4), n_normal=int(sel.sum()))
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
