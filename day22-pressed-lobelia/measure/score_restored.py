#!/usr/bin/env python
"""Overlap of the completed model with the outline, against the first model and against a mirrored flower spike.
Run: python score_restored.py OUTLINE.png specimen.json specimen_restored.json OUT_PREFIX
Exit 1 if a measured leaf changed, the overlap dropped or the mirrored spike fits as well."""

import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import extract as E
import press as P
import restore as RS
import specimen_geom as SG

LEAFY = ("leaf", "bract")


def main(sil, spec_path, rspec_path, prefix):
    spec, rspec = json.load(open(spec_path)), json.load(open(rspec_path))
    real, K = E.extract(sil)
    px_mm, px_cm = real["px_per_cm"] / 10.0, real["px_per_cm"]
    x0, yb = real["x_base_px"], real["y_base_px"]
    S = K["plant"] & ~K["root"]
    zf = SG.classify(real)
    y_f = int(round(yb - zf * px_mm))
    veg = np.zeros_like(S)
    veg[y_f : yb + 1] = True

    def ras(items):
        M = P.raster(items, px_mm, S.shape, x0, yb)
        M[yb + 1 :] = False
        return M

    def scores(M):
        miss = S & ~ndi.binary_dilation(M, iterations=1)
        over = M & ~ndi.binary_dilation(S, iterations=1)
        return dict(
            vegetative=P.overlap(S & veg, M & veg),
            spike=P.overlap(S & ~veg, M & ~veg),
            whole=P.overlap(S, M),
            spike_model_cm2=float((M & ~veg).sum()) / px_cm**2,
            spike_silhouette_cm2=float((S & ~veg).sum()) / px_cm**2,
            uncovered_cm2=float(miss.sum()) / px_cm**2,
            overshoot_cm2=float(over.sum()) / px_cm**2,
        )

    SG.classify(spec)
    first, _ = SG.build(spec, "pressed", seed=1)
    rest, _ = RS.build(rspec, "pressed", seed=1)
    mirr, _ = RS.build(rspec, "pressed", seed=1, mirror=True)
    other, _ = RS.build(rspec, "pressed", seed=2)
    Mf, Mr, Mm = ras(first), ras(rest), ras(mirr)
    sf, sr, sm_ = scores(Mf), scores(Mr), scores(Mm)

    # ---- measured leaves are the same in the restored build
    leafy = [o for o in spec["organs"] if o["kind"] in LEAFY]

    def own(items, k):
        return ras([it for it in items if it["organ"] == k and it["kind"] in LEAFY])

    same = twin_same = 0
    for o in leafy:
        ro = rspec["organs"][o["id"]]
        rec = all(ro[f] == o[f] for f in ("attach_mm", "side", "length_mm"))
        a = own(first, o["id"])
        same += int(rec and a.any() and np.array_equal(a, own(rest, o["id"])))
        twin_same += int(np.array_equal(a, own(other, o["id"])))
    _, info = RS.build(rspec, "living", seed=1)
    by_id = {c["id"]: c for c in info["measured_check"]}
    liv_ok = 0
    for o in leafy:
        c = by_id.get(o["id"])
        I = SG.leaf_intrinsic(o, np.random.default_rng([1, o["id"]]))
        liv_ok += int(
            c is not None
            and abs(c["node_mm"] - o["attach_mm"][1]) < 0.01
            and c["side"] == o["side"]
            and abs(c["length_mm"] - float(I["ds"].sum())) < 0.01
        )
    n = len(leafy)
    r1 = same == n and liv_ok == n
    r1_twin = twin_same < n
    r2 = sr["vegetative"] >= sf["vegetative"] and sr["spike"] >= sf["spike"]
    r4 = sm_["spike"] < sr["spike"]
    lines = [
        (
            "measured leaves unchanged",
            r1,
            f"pressed shapes identical {same}/{n}; living node, side and length identical {liv_ok}/{n}",
        ),
        (
            "other tooth seed changes them",
            r1_twin,
            f"identical {twin_same}/{n} (must be under {n})",
        ),
        (
            "completed model fits no worse than the first",
            r2,
            f"stem and leaves {sr['vegetative']:.3f} (first model {sf['vegetative']:.3f}); spike {sr['spike']:.3f} (first model {sf['spike']:.3f}); whole plant {sr['whole']:.3f} ({sf['whole']:.3f})",
        ),
        (
            "mirrored spike fits worse",
            r4,
            f"spike {sm_['spike']:.3f} mirrored vs {sr['spike']:.3f}",
        ),
    ]
    for name, ok, msg in lines:
        print(f"{name}: {'PASS' if ok else 'FAIL'}: {msg}")
    print(
        f"spike area: silhouette {sr['spike_silhouette_cm2']:.2f} cm2, restored {sr['spike_model_cm2']:.2f}, first model {sf['spike_model_cm2']:.2f}"
    )
    print(
        f"uncovered {sr['uncovered_cm2']:.1f} cm2 (first {sf['uncovered_cm2']:.1f}); overshoot {sr['overshoot_cm2']:.1f} cm2 (first {sf['overshoot_cm2']:.1f}); of {S.sum() / px_cm**2:.1f} cm2"
    )
    json.dump(
        dict(
            first=sf,
            restored=sr,
            mirrored=sm_,
            pressed_leaves_identical=[same, n],
            living_leaves_identical=[liv_ok, n],
            other_seed_identical=[twin_same, n],
            checks={k: bool(v) for k, v, _ in lines},
        ),
        open(f"{prefix}_score.json", "w"),
        indent=1,
    )
    H, W = S.shape
    pan = []
    for M in (None, Mf, Mr):
        im = np.full((H, W, 3), 255, np.uint8)
        if M is None:
            im[K["plant"]] = (200, 200, 200)
            im[S] = (25, 25, 25)
        else:
            im[S & M] = (150, 150, 150)
            im[S & ~M] = (215, 40, 40)
            im[M & ~S] = (40, 90, 220)
        pan.append(np.array(Image.fromarray(im).resize((W * 2, H * 2), Image.NEAREST)))
    can = Image.fromarray(np.concatenate(pan, 1))
    d = ImageDraw.Draw(can)
    for i, t in enumerate(
        (
            "silhouette (roots gray, not scored)",
            "first model: red silhouette only, blue model only",
            "restored model, pressed",
        )
    ):
        d.text((i * W * 2 + 12, 2 * H - 28), t, fill=(0, 0, 0))
    d.line([(0, 2 * y_f), (3 * W * 2, 2 * y_f)], fill=(0, 160, 0), width=1)
    can.save(f"{prefix}_overlay.png")
    return all(ok for _, ok, _ in lines)


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:5]) else 1)
