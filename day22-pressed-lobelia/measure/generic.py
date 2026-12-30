#!/usr/bin/env python
"""Control: a typical plant of the species, scaled to this one's height, pressed and scored the same way.
Layout rules are those of ../species/build_lobelia.py. Fails unless the fitted model wins by 0.25.
Run: python generic.py OUTLINE.png specimen.json OUT_PREFIX"""

import json
import sys

import numpy as np

import score as SC
import specimen_geom as SG

G = SG.G


def generic_spec(real, seed=3, measured_stem=False):
    rng = np.random.default_rng(seed)
    A = np.asarray(real["stem"]["axis_mm"], float)
    H = float(A[-1, 1])
    sc = H / 870.0
    hr = H * rng.uniform(0.72, 0.75)
    z = np.linspace(0, H, 160)
    if measured_stem:
        stem = {"axis_mm": real["stem"]["axis_mm"], "radius_mm": real["stem"]["radius_mm"]}
    else:
        r = G.stem_radius(z / sc, H / sc, hr / sc) * sc
        stem = {"axis_mm": np.stack([np.zeros_like(z), z], -1).tolist(), "radius_mm": r.tolist()}
    spec = {"stem": stem, "organs": []}
    phi = rng.uniform(0, 2 * np.pi)
    h = 42.0 * sc
    while h < hr - 7 * sc:
        q = (h - 42.0 * sc) / (hr - 56.0 * sc)
        L = (
            float(np.interp(q, [0, 0.15, 0.42, 0.75, 1.0], [62, 105, 135, 110, 72]))
            * sc
            * rng.uniform(0.9, 1.1)
        )
        Wd = L * rng.uniform(0.30, 0.38)
        up = float(np.interp(q, [0, 0.4, 1.0], [24, 42, 56])) + rng.normal(0, 5)
        side = 1 if np.cos(phi) >= 0 else -1
        a, _, rs = SG.stem_point(spec, h)
        spec["organs"].append(SG.synth_organ(a, up if side > 0 else 180 - up, L, Wd, stem_r=rs))
        phi += (137.5 + rng.normal(0, 9)) * np.pi / 180
        h += float(np.interp(q, [0, 0.3, 1.0], [10, 15, 11])) * sc * rng.uniform(0.8, 1.2)
    n_leaves = len(spec["organs"])
    nodes = []
    h = hr
    while h < H - 9 * sc:
        nodes.append(h)
        f = (h - hr) / (H - hr)
        h += (5.0 * (1 - f) ** 1.2 + 2.0) * sc * rng.uniform(0.85, 1.15)
    for k, h in enumerate(nodes):
        f = k / max(len(nodes) - 1, 1)
        phi += (137.5 + rng.normal(0, 8)) * np.pi / 180
        side = 1 if np.cos(phi) >= 0 else -1
        if f < 0.45:
            kind, up, chord = "flower", rng.uniform(26, 42), 26.0 * sc
        else:
            t = float(np.interp(f, [0.45, 0.58, 0.78, 1.0], [1.0, 0.72, 0.38, 0.08]))
            kind, up, chord = "bud", float(np.interp(t, [0, 1], [74, 46])), (6.0 + 14.0 * t) * sc
        a, _, rs = SG.stem_point(spec, h)
        hd = (up if side > 0 else 180 - up) * np.pi / 180
        base = a + rs * np.array([side, 0.0])
        tip = base + chord * np.array([np.cos(hd), np.sin(hd)])
        spec["organs"].append(
            dict(
                attach_mm=a.tolist(),
                side=side,
                base_mm=base.tolist(),
                tip_mm=tip.tolist(),
                length_mm=chord,
                kind=kind,
                ragged=2.5,
                solidity=0.6,
                merged=False,
            )
        )
    return spec, n_leaves, len(nodes)


if __name__ == "__main__":
    sil, spec_path, prefix = sys.argv[1:4]
    real = json.load(open(spec_path))
    fit = json.load(open(f"{prefix}_score.json"))
    rows = []
    for tag, ms in (("straight", False), ("stem", True)):
        g, nl, nf = generic_spec(real, 3, ms)
        r = SC.score(
            sil, g, f"{prefix}_generic_{tag}", label=f"generic, {'measured' if ms else 'straight'} stem"
        )
        rows.append((tag, nl, nf, r["vegetative_rows_overlap"], r["whole_aerial_overlap"]))
        print(
            f"generic ({tag}): {nl} leaves, {nf} flower nodes; vegetative overlap {r['vegetative_rows_overlap']:.3f}, whole plant {r['whole_aerial_overlap']:.3f}"
        )
    gap = fit["vegetative_rows_overlap"] - rows[0][3]
    print(
        f"fitted vegetative overlap {fit['vegetative_rows_overlap']:.3f}; gap to straight-stem generic {gap:.3f} (need >= 0.25)"
    )
    print(f"generic plant scores lower: {'PASS' if gap >= 0.25 else 'FAIL'}")
    json.dump(
        {"fitted": fit["vegetative_rows_overlap"], "generic": rows, "gap": gap, "pass": bool(gap >= 0.25)},
        open(f"{prefix}_gap.json", "w"),
        indent=1,
    )
    sys.exit(0 if gap >= 0.25 else 1)
