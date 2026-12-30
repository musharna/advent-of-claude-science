"""Playback of the baked poses (poses.pkl from pose.py); numpy only, so Blender can import it."""

import os
import pickle

import numpy as np


def rodrigues(axis, ang):
    x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


class Play:
    """verts(name, s, swing): s 0 = pressed, 1 = standing; swing = extra turn about the stem (rad)."""

    def __init__(self, path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "poses.pkl")):
        self.__dict__.update(pickle.load(open(path, "rb")))
        # flat organs lie in thin layers (mm toward the camera), the hidden leaf behind the stem
        self.layer = {n: 0.8 + 0.04 * k for k, n in enumerate(self.names)}
        self.layer["Leaf_hidden"] = -1.2
        self.lift = {n: self._lift(n) for n in self.names if self.d[n][0] == "turn"}

    def _lift(self, n):
        """Share of its layer each point gets: none inside the stem, so that organs grow out of it, all beyond."""
        V = self.d[n][1] + self.d[n][3]
        out = np.abs(V[:, 0] - self.x_sheet(V[:, 2])) - np.interp(V[:, 2], self.A[:, 1], self.rp)
        far = np.linalg.norm(self.d[n][1], axis=1)  # a blade that crosses the stem again passes in front of it
        u = np.clip(np.maximum(out / 4, (far - 14) / 8), 0, 1)
        return u * u * (3 - 2 * u)

    def x_live(self, z):
        return np.interp(z, self.L[:, 1], self.L[:, 0])

    def z_sheet(self, z):
        return np.interp(z, self.zu, self.A[:, 1])

    def x_sheet(self, z):
        return np.interp(z, self.A[:, 1], self.A[:, 0])

    def axis_x(self, z, s):
        return float((1 - s) * self.x_sheet(self.z_sheet(z)) + s * self.x_live(z))

    def verts(self, n, s, swing=0.0):
        """s may be a function of height for the stem, so that it moves together with what it carries."""
        d = self.d[n]
        if d[0] == "lerp":
            if callable(s):
                s = np.array([s(z) for z in np.linspace(0, self.H, 60)])
                s = np.interp(d[2][:, 2], np.linspace(0, self.H, 60), s)[:, None]
            return (1 - s) * d[1] + s * d[2]
        _, lp, ll, bp, bl, ax, ang = d
        V = ((1 - s) * lp + s * ll) @ rodrigues(ax, ang * s).T + (1 - s) * bp + s * bl
        V[:, 1] -= (1 - s) * self.layer[n] * self.lift[n]
        if swing:
            c = np.array([self.axis_x(bl[2], s), 0.0, 0.0])
            V = (V - c) @ rodrigues((0.0, 0.0, 1.0), swing).T + c
        return V

    def side(self, n):
        """+1 if the organ was pressed to the right of the stem, -1 to the left."""
        d = self.d[n]
        return 1 if (d[1].mean(0) + d[3])[0] >= self.x_sheet(self.z_sheet(d[4][2])) else -1

    def swings(self, seed):
        """Extra turn of every organ (rad): a new direction around the stem on the side it was pressed to.
        A flower and its bract turn together. Seed 0 keeps the directions of the model."""
        rng = np.random.default_rng(100 + seed)
        out, group = {}, {}
        for n in self.names:
            if self.d[n][0] == "lerp" or "apex" in n:
                out[n] = 0.0
                continue
            key = n if n.startswith("Leaf") else n.split("_")[1]
            if key not in group:
                to = rng.uniform(-78, 78) * np.pi / 180 + (0 if self.side(n) > 0 else np.pi)
                group[key] = 0.0 if seed == 0 else (to - self.phi[n] + np.pi) % (2 * np.pi) - np.pi
            out[n] = group[key]
        return out
