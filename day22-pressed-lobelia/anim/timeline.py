"""Shared clock for the Blender frames and the final composite: camera, pose and turn at time t (s). Plain math."""

W, H, FPS = 1080, 1350, 30
# scene starts (s): plant starts to stand, whole plant in view, guesses marked, four plants, leaves swing, flatten, end card
T = dict(press=9.2, whole=16.4, gray=17.4, quad=24.0, swing=26.2, flatten=29.8, end=34.2)
R0, R1 = 8.1, 18.2  # color frames
G0, G1 = 17.3, 24.7  # the same plant with the guesses marked
Q0, Q1 = 24.0, 31.5  # four plants; the last frame holds
Q_PX, Q_BASE, Q_X = (
    1.44,
    1200,
    (150, 410, 670, 930),
)  # their scale (px per mm), crown height and stem positions
PX_MM = 1.96  # outline scale on screen while the plant is flat
CX, BASE_Y = 742, 1238  # where the crown of the plant sits on screen while flat
LENS, SENSOR = 85.0, 36.0


def E(t, a, b):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def mix(a, b, u):
    return a + (b - a) * u


def keys(t, ks):
    """Smooth path through (time, value...) keys."""
    if t <= ks[0][0]:
        return ks[0][1:]
    for a, b in zip(ks[:-1], ks[1:]):
        if t < b[0]:
            u = E(t, a[0], b[0])
            return tuple(mix(p, q, u) for p, q in zip(a[1:], b[1:]))
    return ks[-1][1:]


VH0 = H / PX_MM  # view height (mm) at the flat scale
Z0 = (BASE_Y - H / 2) / PX_MM  # height of the frame center above the crown


def camera(t):
    """Frame center height (mm), view height (mm), screen x of the stem (px), camera lift (deg)."""
    p = T["press"]
    return keys(
        t,
        [
            (p - 0.2, Z0, VH0, CX, 0.0),
            (p + 1.9, 285.0, 330.0, 700, 12.0),
            (p + 2.8, 330.0, 320.0, 700, 14.0),
            (p + 4.1, 498.0, 245.0, 700, 10.0),
            (p + 5.6, 508.0, 232.0, 700, 10.0),
            (T["whole"] + 0.4, 278.0, 690.0, 700, 24.0),
        ],
    )


def turn(t):
    """Plant's turn about its stem (deg)."""
    p = T["press"]
    if t < p + 1.0:
        return 0.0
    return 0.5 * 24 * min(t - p - 1.0, 1.0) ** 2 + 24 * max(t - p - 2.0, 0.0)


def pose(t, z, H_mm):
    """0 = pressed, 1 = standing, for something attached at height z; opens from the bottom up."""
    p = T["press"]
    d = 3.3 * max(min(z / H_mm, 1.0), 0.0) ** 1.25
    return E(t, p + 0.2 + d, p + 1.9 + d)


def quad_pose(t):
    """The four plants at the end: standing, then pressed flat again."""
    return 1.0 - E(t, T["flatten"], T["flatten"] + 1.6)


def quad_swing(t):
    """0 = all four alike, 1 = leaves of each plant in their own directions."""
    return E(t, T["swing"], T["swing"] + 1.6)


def quad_lift(t):
    """Camera lift over the four plants (deg); level once they are flat."""
    return mix(24.0, 16.0, E(t, Q0, T["flatten"])) * (1.0 - E(t, T["flatten"], T["flatten"] + 1.6))


def gray(t):
    return E(t, T["gray"], T["gray"] + 0.6)
