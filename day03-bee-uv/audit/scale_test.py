"""Audit of day03-bee-uv: rescore saved U-Net predictions vs brightness at coarse vs fine spatial scale,
plus a fixed equal-weight brightness+U-Net average. CPU only, reads working data read-only.
Usage: python scale_test.py <workdir> <scores.csv>"""
import csv, signal, sys
import numpy as np
from scipy import ndimage
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(500)

W, SC = sys.argv[1], sys.argv[2]
D = np.load(f"{W}/out/data.npz")
idx = {i: k for k, i in enumerate(D["ids"])}
rows = [r for r in csv.DictReader(open(SC)) if r["run"] == "A" or (r["run"][:1] == "B" and r["run"][1:].isdigit())]

def std(a, m): return (a - a[m].mean()) / (a[m].std() + 1e-6)
def r_in(p, t, m):
    a, b = p[m], t[m]
    return 0.0 if a.std() < 1e-9 else float(np.corrcoef(a, b)[0, 1])
def nblur(a, m, s):  # normalized convolution: blur inside the mask only
    mf = m.astype(np.float64)
    return ndimage.gaussian_filter(a * mf, s) / np.maximum(ndimage.gaussian_filter(mf, s), 1e-6)
def bullseye(a, m):
    lab, n = ndimage.label(m); yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]; rd = np.zeros(m.shape)
    for k in range(1, n + 1):
        c = lab == k; cy, cx = yy[c].mean(), xx[c].mean(); rad = np.sqrt(c.sum() / np.pi)
        rd[c] = np.hypot(yy[c] - cy, xx[c] - cx) / max(rad, 1)
    a = std(a, m); i, o = m & (rd < 0.4), m & (rd > 0.6)
    return a[i].mean() - a[o].mean() if i.any() and o.any() else np.nan

out = []
for r in rows:
    k = idx[r["id"]]; m = D["mask"][k]; v = D["vis"][k].astype(np.float64)
    t = std(D["uv"][k].astype(np.float64), m)
    p = np.load(f"{W}/out/pred/{r['run']}/{r['id']}.npy").astype(np.float64)
    b = v.mean(0)
    row = dict(test=r["run"][0], id=r["id"], pub_unet=float(r["unet"]), pub_bright=float(r["brightness"]),
               unet=r_in(p, t, m), bright=r_in(b, t, m),
               avg=r_in(std(p, m) + std(b, m), t, m))
    me = ndimage.binary_erosion(m, iterations=6)
    for s in (4, 8, 16):
        pc, bc, tc = nblur(p, m, s), nblur(b, m, s), nblur(t, m, s)
        row[f"unet_c{s}"], row[f"bright_c{s}"] = r_in(pc, tc, m), r_in(bc, tc, m)
        row[f"unet_f{s}"], row[f"bright_f{s}"] = r_in(p - pc, t - tc, m), r_in(b - bc, t - tc, m)
    row["unet_er"], row["bright_er"] = (r_in(p, t, me), r_in(b, t, me)) if me.sum() > 200 else (np.nan, np.nan)
    row["true_be"], row["unet_be"], row["bright_be"] = bullseye(t, m), bullseye(p, m), bullseye(b, m)
    out.append(row)

for T in ("A", "B"):
    R = [o for o in out if o["test"] == T]; n = len(R)
    dev = max(max(abs(o["unet"] - o["pub_unet"]), abs(o["bright"] - o["pub_bright"])) for o in R)
    print(f"== Test {T} ({n} photos); positive control: max |recomputed - published r| = {dev:.4f}")
    def line(lab, a, b):
        A_, B_ = np.array([o[a] for o in R]), np.array([o[b] for o in R]); ok = ~np.isnan(A_) & ~np.isnan(B_)
        print(f"  {lab:28s} median r U-Net {np.median(A_[ok]):.2f}  brightness {np.median(B_[ok]):.2f}  U-Net wins {int((A_[ok] > B_[ok]).sum())}/{ok.sum()}")
    line("full res (published)", "unet", "bright")
    line("avg(z U-Net, z bright) vs bright", "avg", "bright")
    for s in (4, 8, 16):
        line(f"coarse (blur sigma {s}px)", f"unet_c{s}", f"bright_c{s}")
        line(f"fine (residual, sigma {s}px)", f"unet_f{s}", f"bright_f{s}")
    line("mask eroded 6px", "unet_er", "bright_er")
    tb = np.array([o["true_be"] for o in R])
    for lab in ("unet", "bright"):
        pb = np.array([o[f"{lab}_be"] for o in R])
        print(f"  bullseye across flowers: {lab:6s} r {np.corrcoef(pb, tb)[0,1]:.2f}  mean |err| {np.mean(np.abs(pb - tb)):.2f}")
with open(sys.argv[3] if len(sys.argv) > 3 else "/dev/null", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
