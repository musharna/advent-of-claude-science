#!/usr/bin/env python
"""Tests extract.py on made-up pressed plants with known leaves, and its scale on the real outline.
Also checks that a wrong scale, a missing bar and wrong answers are caught.
Run: python test_extract.py   (about 1 minute; exit 1 if a check fails)"""

import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import extract as E
import press as P
import specimen_geom as SG

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "out", "planted")
PX_MM = 3.0
REAL = os.path.join(HERE, "Lobelia_Siphilitica1.png")
HEIGHT_CM = 61.3  # as listed with the outline (Zenodo 21764522)


def planted_spec(seed):
    """A specimen made from known numbers: 9 separate leaves and one overlapping pair."""
    rng = np.random.default_rng(seed)
    Hs = 500.0
    z = np.linspace(0, Hs, 160)
    lean = rng.uniform(-14, 14)
    x = lean * np.sin(z / 320.0) + rng.uniform(-6, 6) * (z / Hs) ** 2
    spec = {
        "stem": {
            "axis_mm": np.stack([x, z], -1).tolist(),
            "radius_mm": np.linspace(1.7, 0.8, 160).tolist(),
        },
        "organs": [],
    }
    truth = []
    side = int(rng.choice([-1, 1]))
    for i in range(9):
        zz = 50.0 + 42.0 * i + rng.uniform(-4, 4)
        L = rng.uniform(28, 75)
        Wd = L * rng.uniform(0.26, 0.40)
        up = rng.uniform(25, 62)  # degrees above horizontal
        truth.append(
            dict(
                z=zz,
                side=side,
                L=L,
                W=Wd,
                heading=up if side > 0 else 180 - up,
                bend=rng.uniform(-14, 14) * side,
                pair=False,
            )
        )
        side = -side
    for dz, up in (
        (0.0, 30.0),
        (13.0, 38.0),
    ):  # two leaves on one side that lie across each other
        truth.append(dict(z=440.0 + dz, side=1, L=62.0, W=22.0, heading=up, bend=0.0, pair=True))
    for t in truth:
        a, _, rs = SG.stem_point(spec, t["z"])
        o = SG.synth_organ(a, t["heading"], t["L"], t["W"], stem_r=rs, bend_deg=t["bend"])
        t["W"] = o["max_width_mm"]
        spec["organs"].append(o)
    return spec, truth


def write_png(spec, path, seed, bar_px=300, bar=True):
    """Press the planted specimen and draw it like a deposit file: black on clear, bar, label."""
    H, W = 1750, 700
    x0, yb = 330.0, 1620
    items, _ = SG.build(spec, "pressed", seed=seed)
    m = P.raster(items, PX_MM, (H, W), x0, yb)
    rng = np.random.default_rng(seed + 50)
    yy, xx = np.mgrid[0:H, 0:W]
    # root crown: an irregular mass that starts at the planted zero height, never above it
    ang = np.arctan2(yy - (yb + 20), xx - x0)
    rad = 30 + 5 * np.sin(5 * ang + rng.uniform(0, 6)) + 3 * np.sin(11 * ang + rng.uniform(0, 6))
    m |= (np.hypot(yy - (yb + 20), xx - x0) < rad) & (yy > yb)
    if bar:
        m[1730:1734, 380 : 380 + bar_px] = True
    for k in range(4):  # label text above the bar
        m[1716:1724, 500 + 14 * k : 506 + 14 * k] = True
    im = np.zeros((H, W, 4), np.uint8)
    im[..., 3] = np.where(m, 255, 0)
    Image.fromarray(im).save(path)


def run_extract(png, out, *extra):
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "extract.py"), png, out, *extra],
        capture_output=True,
        text=True,
        timeout=600,
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def compare(truth, got):
    """Match planted leaves to extracted organs and test the limits."""
    organs = got["organs"]
    singles = [t for t in truth if not t["pair"]]
    free = [o for o in organs if not o["merged"]]
    used, dz, dl, dw, sides = set(), [], [], [], 0
    for t in singles:
        cand = [(abs(o["attach_mm"][1] - t["z"]), i) for i, o in enumerate(free) if i not in used]
        if not cand:
            continue
        d, i = min(cand)
        used.add(i)
        o = free[i]
        dz.append(d)
        dl.append(abs(o["length_mm"] - t["L"]) / t["L"])
        dw.append(abs(o["max_width_mm"] - t["W"]) / t["W"])
        sides += int(o["side"] == t["side"])
    pair = [o for o in organs if o["merged"]]
    r = dict(
        planted=len(singles),
        found=len(free),
        matched=len(dz),
        side_ok=sides,
        dz_med=float(np.median(dz)),
        dz_max=float(np.max(dz)),
        dl_med=float(np.median(dl)),
        dl_max=float(np.max(dl)),
        dw_med=float(np.median(dw)),
        pair_flagged=len(pair),
    )
    r["ok"] = bool(
        r["found"] == r["planted"] == r["matched"]
        and r["side_ok"] == r["planted"]
        and r["dz_med"] <= 3.0
        and r["dz_max"] <= 8.0
        and r["dl_med"] <= 0.05
        and r["dl_max"] <= 0.12
        and r["dw_med"] <= 0.10
        and r["pair_flagged"] == 2
    )
    return r


def fmt(r):
    return (
        f"leaves {r['found']}/{r['planted']} found, sides {r['side_ok']}/{r['planted']}, height err median {r['dz_med']:.2f} max {r['dz_max']:.2f} mm, "
        f"length err median {100 * r['dl_med']:.1f}% max {100 * r['dl_max']:.1f}%, width err median {100 * r['dw_med']:.1f}%, overlapping pair flagged {r['pair_flagged']}/2"
    )


def main():
    os.makedirs(TMP, exist_ok=True)
    fails = 0
    # ---- planted truth, two seeds, through the command line
    for seed in (11, 12):
        spec, truth = planted_spec(seed)
        png, js = (
            os.path.join(TMP, f"planted_{seed}.png"),
            os.path.join(TMP, f"planted_{seed}.json"),
        )
        write_png(spec, png, seed)
        rc, msg = run_extract(png, js, "--debug", os.path.join(TMP, f"planted_{seed}_debug.png"))
        if rc != 0:
            print(f"planted plant, seed {seed}: FAIL, extract.py stopped: {msg[-200:]}")
            fails += 1
            continue
        r = compare(truth, json.load(open(js)))
        print(f"planted plant, seed {seed}: {'PASS' if r['ok'] else 'FAIL'}: {fmt(r)}")
        fails += not r["ok"]
        if seed == 11:
            # must-fail twins: truth lengths 20% off, and a bar drawn 10% too long
            bad = [dict(t, L=t["L"] * 1.2) for t in truth]
            rb = compare(bad, json.load(open(js)))
            png2, js2 = (
                os.path.join(TMP, "planted_badbar.png"),
                os.path.join(TMP, "planted_badbar.json"),
            )
            write_png(spec, png2, seed, bar_px=330)
            rc2, _ = run_extract(png2, js2)
            rs = compare(truth, json.load(open(js2))) if rc2 == 0 else {"ok": False, "dl_med": float("nan")}
            seen = (not rb["ok"]) and (not rs["ok"])
            print(
                f"wrong truth and wrong bar: {'PASS' if seen else 'FAIL'}: wrong truth rejected={not rb['ok']} (length err median {100 * rb['dl_med']:.1f}%), "
                f"wrong bar rejected={not rs['ok']} (length err median {100 * rs['dl_med']:.1f}%)"
            )
            fails += not seen
            # ---- no scale bar
            png3 = os.path.join(TMP, "planted_nobar.png")
            write_png(spec, png3, seed, bar=False)
            rc3, msg3 = run_extract(png3, os.path.join(TMP, "planted_nobar.json"))
            ok3 = rc3 != 0 and "scale bar" in msg3 and rc == 0
            print(
                f"planted, bar erased: {'PASS' if ok3 else 'FAIL'}: exit {rc3}, message '{msg3[-60:]}'; clean twin exit {rc}"
            )
            fails += not ok3
    # ---- the real outline
    js = os.path.join(TMP, "real.json")
    rc, msg = run_extract(REAL, js)
    im = np.array(Image.open(REAL))
    a = im[..., 3] > 128
    lab, _, (bar_i, _, bar_w) = E.find_bar(a)  # erase the bar and nothing else
    im2 = im.copy()
    im2[..., 3][lab == bar_i] = 0
    png4 = os.path.join(TMP, "real_nobar.png")
    Image.fromarray(im2).save(png4)
    rc4, msg4 = run_extract(png4, os.path.join(TMP, "real_nobar.json"))
    ok = rc4 != 0 and "scale bar" in msg4 and rc == 0
    print(
        f"real outline, bar erased ({bar_w} px wide): {'PASS' if ok else 'FAIL'}: exit {rc4}, message '{msg4[-60:]}'; clean twin exit {rc}"
    )
    fails += not ok
    h = json.load(open(js))["bbox_height_cm"]
    e = abs(h - HEIGHT_CM) / HEIGHT_CM
    print(f"scale: {'PASS' if e <= 0.02 else 'FAIL'}: {h} cm, listed as {HEIGHT_CM} cm, {100 * e:.1f}%")
    fails += e > 0.02
    rc5, _ = run_extract(REAL, os.path.join(TMP, "real_bar9.json"), "--bar-cm", "9")
    h9 = json.load(open(os.path.join(TMP, "real_bar9.json")))["bbox_height_cm"]
    e9 = abs(h9 - HEIGHT_CM) / HEIGHT_CM
    print(
        f"bar read as 9 cm: {'PASS' if e9 > 0.02 else 'FAIL'}: {h9} cm, {100 * e9:.1f}% off, rejected={e9 > 0.02}"
    )
    fails += e9 <= 0.02
    print("ALL CONTROLS PASS" if fails == 0 else f"{fails} CONTROL(S) FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
