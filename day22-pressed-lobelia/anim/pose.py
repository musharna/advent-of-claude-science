"""Bakes the pressed and the standing plant into poses.pkl for play.py (mm; X right, Z up, camera on -Y).
Both shapes come from ../measure/restore.py; each organ turns from one to the other while its shape relaxes.
Lower leaves, leaf scars and the basal bud (nothing on the sheet) are left out.
Run: python pose.py   (prints the largest distance from the meshes of restore.py)"""

import json
import os
import pickle
import sys

import numpy as np
from scipy import ndimage as ndi

MEASURE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "measure")
sys.path.insert(0, MEASURE)
import restore as RS
import specimen_geom as SG  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from play import Play  # noqa: E402

FLAT = 0.05  # thickness of a pressed flower or root clump relative to life


def log_rot(R):
    ang = float(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    if ang < 1e-9:
        return np.array([0.0, 0, 1]), 0.0
    if np.pi - ang < 1e-4:
        w, V = np.linalg.eigh((R + R.T) / 2)
        return V[:, -1], ang
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return v / np.linalg.norm(v), ang


def kabsch(A, B):
    """Rotation that best carries the centered points A onto the centered points B."""
    U, _, Vt = np.linalg.svd(A.T @ B)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    return Vt.T @ D @ U.T


def clean_leaves(spec):
    """Repairs what neighbors did to the measured leaf edges."""
    for o in spec["organs"]:
        if o["kind"] not in ("leaf", "bract"):
            continue
        # notches one or two samples wide are filled
        lo, hi = (
            ndi.grey_closing(np.pad(np.asarray(o[k], float), 3), size=3)[3:-3] for k in ("lo_mm", "hi_mm")
        )
        mid, base = np.asarray(o["midrib_mm"], float), np.asarray(o["base_mm"], float)
        if o["id"] in (2, 3):  # the traced midrib jumps between leaves: use the middle of the blade
            t = np.gradient(mid, axis=0)
            t /= np.linalg.norm(t, axis=1)[:, None]
            ok = ~(np.asarray(o["cut_lo"], bool) | np.asarray(o["cut_hi"], bool))
            if o["id"] == 2:
                ok[:7] = False
            off = np.where(ok, (hi - lo) / 2, 0.0)
            w = np.where(ok, (hi + lo) / 2, np.maximum(lo, hi))
            mid = mid + off[:, None] * np.stack([-t[:, 1], t[:, 0]], -1)
            if o["id"] == 2:  # nothing usable near its base: straight from the stem to the first good sample
                u = np.linspace(0, 1, 10)[1:-1]
                mid[:8] = base + u[:, None] * (mid[8] - base)
                w[:8] = w[8] * (0.2 + 0.8 * u * u * (3 - 2 * u))
            mid = ndi.gaussian_filter1d(mid, 1.2, axis=0, mode="nearest")
            lo = hi = ndi.gaussian_filter1d(w, 0.8, mode="nearest")
        if o["id"] == 7:  # its midrib wobbles enough to crease the blade
            mid = ndi.gaussian_filter1d(mid, 2.0, axis=0, mode="nearest")
        if o["id"] == 4:  # steps in its edge, where a neighbor was cut away, that the outline does not have
            lo, hi = (ndi.gaussian_filter1d(v, 1.5, mode="nearest") for v in (lo, hi))
        n, top = len(lo), max(lo.max(), hi.max())
        u = np.clip(np.arange(n) / 5, 0, 1)
        cap = top * (0.4 + 0.6 * u * u * (3 - 2 * u))  # blades narrow to the stem
        if o["id"] != 0:  # and to the tip; the lowest left leaf is blunt on the sheet
            cap[-3:] = np.minimum(cap[-3:], top * np.array([0.28, 0.17, 0.07]))
        o["lo_mm"], o["hi_mm"] = np.minimum(lo, cap).tolist(), np.minimum(hi, cap).tolist()
        o["midrib_mm"] = mid.tolist()
    return spec


def frame(x, z):
    x = x / np.linalg.norm(x)
    z = z - (z @ x) * x
    z = z / np.linalg.norm(z)
    return np.stack([x, np.cross(z, x), z], 1)


class Poser:
    def __init__(self, seed=1):
        spec = clean_leaves(json.load(open(os.path.join(MEASURE, "specimen_restored.json"))))
        pressed, _ = RS.build(spec, "pressed", seed=seed)
        living, self.info = RS.build(spec, "living", seed=seed)
        self.living = {
            i["name"]: i for i in living if i["kind"] not in ("leaf_lower", "leaf_scar", "basal_bud")
        }
        self.pressed = {i["name"]: i for i in pressed}
        self.names = list(self.living)
        A = np.asarray(spec["stem"]["axis_mm"], float)
        rp = np.asarray(spec["stem"]["radius_mm"], float)
        al = -np.arctan2(A[-1, 0], A[-1, 1])
        zu = -A[:, 0] * np.sin(al) + A[:, 1] * np.cos(al)
        liv = RS.living_stem(spec)[0]
        L = np.asarray(liv["stem"]["axis_mm"], float)
        rl = np.asarray(liv["stem"]["radius_mm"], float)
        self.H = float(L[-1, 1])
        self.A, self.L, self.zu, self.rp = A, L, zu, rp
        self.x_live = lambda z: np.interp(z, L[:, 1], L[:, 0])
        self.z_sheet = lambda z: np.interp(z, zu, A[:, 1])  # standing height -> height on the sheet
        self.x_sheet = lambda z: np.interp(z, A[:, 1], A[:, 0])
        self.d = {}
        for n, it in self.living.items():
            Vl = SG.world_vertices(it)
            if n == "Stem":
                zp = self.z_sheet(Vl[:, 2])
                k = np.interp(zp, A[:, 1], rp) / np.maximum(np.interp(Vl[:, 2], L[:, 1], rl), 0.2)
                Vp = np.stack(
                    [
                        self.x_sheet(zp) + (Vl[:, 0] - self.x_live(Vl[:, 2])) * k,
                        Vl[:, 1] * 0.35,
                        zp,
                    ],
                    -1,
                )
                self.d[n] = ("lerp", Vp, Vl)
            elif n == "Roots":
                self.d[n] = ("lerp", Vl * [1, FLAT, 1] + [A[0, 0], 0, 0], Vl)
            elif it["kind"] in ("leaf", "bract"):
                Vp = SG.world_vertices(self.pressed[n])
                nb = 11
                self.d[n] = self._turn(Vp, Vl, Vp[:nb].mean(0), Vl[:nb].mean(0), Vp, Vl)
            elif (
                it["kind"] == "bract_assumed"
            ):  # flattened copy of the standing bract laid where the pressed one lies
                P = SG.world_vertices(self.pressed[n])
                Fl, pl, ll = self._bract_frame(Vl, 7)
                Fp, pp, lp = self._bract_frame(P, 11)
                Fp = frame(Fp[:, 0], np.array([0.0, -1, 0]))
                loc = (Vl - pl) @ Fl * [lp / ll, lp / ll, FLAT]
                self.d[n] = self._turn_R(Fl, Fp, loc, (Vl - pl) @ Fl, pp, pl)
            else:  # flower, fruit, bud: same mesh, two placements
                V = np.concatenate(it["mb"].v, 0)
                Ml, Mp = it["M"], self.pressed[n]["M"]
                sl = [np.linalg.norm(Ml[:3, i]) for i in range(3)]
                sp = [np.linalg.norm(Mp[:3, i]) for i in range(3)]
                Fl, Fp = Ml[:3, :3] / sl, Mp[:3, :3] / sp
                self.d[n] = self._turn_R(Fl, Fp, V * sp, V * sl, Mp[:3, 3], Ml[:3, 3])
        self.basis = {n: self.living[n]["basis"] for n in self.names}
        self.kind = {n: self.living[n]["kind"] for n in self.names}

    def phi(self, n):
        """Direction of an organ around the stem in the standing plant (rad, 0 = right of the sheet)."""
        if self.d[n][0] == "lerp":
            return None
        V = SG.world_vertices(self.living[n])
        v = V.mean(0) - self.d[n][4]
        return float(np.arctan2(v[1], v[0]))

    @staticmethod
    def _bract_frame(V, nb):
        base = V[:nb].mean(0)
        far = V[np.argmax(np.linalg.norm(V - base, axis=1))]
        lat = V[nb * 8 + nb - 1] - V[nb * 8]
        x = far - base
        return frame(x, np.cross(x, lat)), base, float(np.linalg.norm(x))

    @staticmethod
    def _turn(Vp, Vl, bp, bl, A, B):
        R = kabsch(A - bp, B - bl)  # pressed -> standing
        ax, ang = log_rot(R)
        return ("turn", (Vp - bp), (Vl - bl) @ R, bp, bl, ax, ang)

    @staticmethod
    def _turn_R(Fl, Fp, lp, ll, bp, bl):
        ax, ang = log_rot(Fl @ Fp.T)
        return ("turn", lp @ Fp.T, ll @ Fp.T, bp, bl, ax, ang)


def check(B, P):
    """End poses against the meshes of restore.py; largest distance in mm per kind of organ."""
    out = {}
    for n in P.names:
        Vl = SG.world_vertices(B.living[n])
        out.setdefault(B.kind[n], [0.0, 0.0])
        out[B.kind[n]][1] = max(out[B.kind[n]][1], float(np.abs(P.verts(n, 1.0) - Vl).max()))
        Vp = SG.world_vertices(B.pressed[n]) if n in B.pressed else None
        if Vp is not None and Vp.shape == Vl.shape:
            out[B.kind[n]][0] = max(out[B.kind[n]][0], float(np.abs(P.verts(n, 0.0) - Vp).max()))
        else:
            out[B.kind[n]][0] = float("nan")
    return out


if __name__ == "__main__":
    B = Poser()
    mesh = {
        n: (B.living[n]["mb"].v, B.living[n]["mb"].f, B.living[n]["mb"].uv, B.living[n]["mb"].mat)
        for n in B.names
    }
    out = dict(
        names=B.names,
        d=B.d,
        A=B.A,
        L=B.L,
        zu=B.zu,
        rp=B.rp,
        H=B.H,
        basis=B.basis,
        kind=B.kind,
        mesh=mesh,
        color={n: B.living[n].get("color") for n in B.names},
        phi={n: B.phi(n) for n in B.names},
    )
    pickle.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "poses.pkl"), "wb"))
    for k, (a, b) in check(B, Play()).items():
        print(f"{k:14s} pressed {a:.6f} mm   standing {b:.6f} mm")
