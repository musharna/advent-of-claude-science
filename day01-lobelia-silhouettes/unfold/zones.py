"""Zones where the code's unfold and the hand silhouette disagree: connected patches only one of them
has, beyond the 1.5 mm scoring tolerance from the other, at least 0.3 cm2, numbered largest first.
Inputs: as unfold.py (cutout, SAM 3 masks, hand silhouettes) plus base and tip marks.
Outputs: out/audit_<NAME>.png (gray both, orange code only, blue hand only) and out/audit_<NAME>.csv.
Usage: python zones.py NAME KEY BASEX,BASEY TIPX,TIPY"""

import csv
import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unfold

d, RES = unfold.d, unfold.RES
TOL = int(round(0.15 * RES))
MIN = 0.3 * RES**2
Z = 2  # picture scale


def compute(name, key, b, t, variant="attach"):
    """Upright code mask U, hand mask H, zones (largest first), plus what is needed to map sheet pixels there."""
    L = unfold.load_layers(key, key)
    base, tip = (
        unfold.marks.snap(L["A"], np.asarray(b, float)),
        unfold.marks.snap(L["A"], np.asarray(t, float)),
    )
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    S, hcm, _ = d.load_sil(sp[name])
    pp, _ = unfold.build(L, base, tip, variant)
    tmp = os.path.join(HERE, "out", f"audit_{name}_plain.png")
    U0, H0, r = unfold.overlay(S, pp, tmp)
    os.remove(tmp)
    U, H = [d.warp(x.astype(np.float32), -r["theta"], 1.0) > 0.5 for x in (U0, H0)]
    grow = lambda mk: cv2.dilate(mk.astype(np.uint8), d._disk(TOL)) > 0
    zones = []
    for who, mk, full in (
        ("code only", U & ~grow(H), U & ~H),
        ("hand only", H & ~grow(U), H & ~U),
    ):
        lab, n = ndi.label(grow(mk) & full, np.ones((3, 3), bool))
        for c in range(1, n + 1):
            comp = lab == c
            if comp.sum() >= MIN:
                cy, cx = ndi.center_of_mass(comp)
                zones.append(
                    dict(
                        who=who,
                        cm2=round(comp.sum() / RES**2, 2),
                        x=cx,
                        y=cy,
                        mask=comp,
                    )
                )
    zones.sort(key=lambda z: -z["cm2"])
    return dict(
        U=U,
        H=H,
        zones=zones,
        pp=pp,
        theta=r["theta"],
        shape0=U0.shape,
        S=S,
        L=L,
        key=key,
        r=r,
        U0=U0,
    )


def main():
    name, key = sys.argv[1], sys.argv[2]
    L = unfold.load_layers(key, key)
    base, tip = [
        unfold.marks.snap(L["A"], np.array([float(v) for v in a.split(",")]))
        for a in sys.argv[3:5]
    ]
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    S, hcm, _ = d.load_sil(sp[name])
    pp, _ = unfold.build(L, base, tip, "attach")
    tmp = os.path.join(HERE, "out", f"audit_{name}_plain.png")
    U, H, r = unfold.overlay(S, pp, tmp)
    U, H = [
        d.warp(x.astype(np.float32), -r["theta"], 1.0) > 0.5 for x in (U, H)
    ]  # hand silhouette upright
    grow = lambda mk: cv2.dilate(mk.astype(np.uint8), d._disk(TOL)) > 0
    only_code, only_hand = U & ~grow(H), H & ~grow(U)
    zones = []
    for who, mk, full in (
        ("code only", only_code, U & ~H),
        ("hand only", only_hand, H & ~U),
    ):
        lab, n = ndi.label(grow(mk) & full, np.ones((3, 3), bool))
        for c in range(1, n + 1):
            comp = lab == c
            if comp.sum() >= MIN:
                cy, cx = ndi.center_of_mass(comp)
                zones.append(
                    dict(
                        who=who,
                        cm2=round(comp.sum() / RES**2, 2),
                        x=cx,
                        y=cy,
                        mask=comp,
                    )
                )
    zones.sort(key=lambda z: -z["cm2"])
    img = np.full(U.shape + (3,), 251, np.uint8)
    img[U & H], img[U & ~H], img[H & ~U] = (
        (190, 190, 190),
        (235, 170, 120),
        (150, 180, 230),
    )
    for z in zones:
        img[z["mask"]] = (215, 95, 20) if z["who"] == "code only" else (40, 90, 200)
    oy, ox = np.nonzero(U | H)
    pad = 130
    img = np.pad(img, ((pad, pad), (pad, pad), (0, 0)), constant_values=251)
    y0, x0 = oy.min() + pad - 40, ox.min() + pad - 120
    img = img[y0 : oy.max() + pad + 40, x0 : ox.max() + pad + 120]
    y0, x0 = y0 - pad, x0 - pad
    big = cv2.resize(img, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
    cxm = (ox.mean() - x0) * Z
    placed = []
    for i, z in enumerate(zones, 1):
        x, y = (z["x"] - x0) * Z, (z["y"] - y0) * Z
        side = -1 if x < cxm else 1
        tx, ty = int(x + side * (70 + np.sqrt(z["cm2"]) * RES * Z / 2)), int(y)
        while any(abs(tx - px) < 60 and abs(ty - py) < 60 for px, py in placed):
            tx += (
                side * 64
            )  # move a label outward until it clears the ones already drawn
        placed.append((tx, ty))
        cv2.line(big, (int(x), int(y)), (tx, ty), (60, 60, 60), 2, cv2.LINE_AA)
        cv2.circle(big, (tx, ty), 26, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(big, (tx, ty), 26, (60, 60, 60), 2, cv2.LINE_AA)
        (tw, th), _ = cv2.getTextSize(str(i), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)
        cv2.putText(
            big,
            str(i),
            (tx - tw // 2, ty + th // 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (20, 20, 20),
            2,
            cv2.LINE_AA,
        )
    cv2.imwrite(os.path.join(HERE, "out", f"audit_{name}.png"), big[..., ::-1])
    os.remove(tmp)
    with open(os.path.join(HERE, "out", f"audit_{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["zone", "who_has_it", "cm2", "verdict"])
        for i, z in enumerate(zones, 1):
            w.writerow([i, z["who"], z["cm2"], ""])
            print(i, z["who"], z["cm2"], "at", int(z["x"] - x0), int(z["y"] - y0))
    tot_c = sum(z["cm2"] for z in zones if z["who"] == "code only")
    tot_h = sum(z["cm2"] for z in zones if z["who"] == "hand only")
    print(
        f"{name}: {len(zones)} zones; code only {tot_c:.1f} cm2, hand only {tot_h:.1f} cm2; hand plant {S.sum() / RES**2:.1f} cm2; picture {big.shape}"
    )


if __name__ == "__main__":
    main()
