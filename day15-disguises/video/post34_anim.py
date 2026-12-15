"""Animated versions of the field guide (post 3) and the fix scorecard (post 4, followed by post2_octopus.mp4).
Numbers as in stills.py: mimics/fixed/v4_clip_l14.txt, octopus/results_v4.txt, panel4/sam4.txt, panel5/fh.txt.
Outputs post3_fieldguide.mp4, post4_fix.mp4 (1080x1350, 30 fps).
Usage: .venv-video/bin/python -I post34_anim.py guide|score|both [t ...]  (times = stills to fhvid/)"""

import multiprocessing as mp
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import skia
from PIL import Image

import masquerade as M
import stills as S

W, H, FPS, E, C, text = M.W, M.H, M.FPS, M.E, M.C, M.text
INK, DIM, RULE, BAD_R = M.INK, M.DIM, M.RULE, M.BAD_R
SERIF_I, SANS, SANS_SB = M.SERIF_I, M.SANS, M.SANS_SB
GOOD, AMBER = S.GOOD, S.AMBER
FH = "/home/mjarnold/advent-work/mimics/panel5/photos/false_head/mimic/Arawacus/255987612_458862783.jpg"
THUMBS = [S.thumb(FH if g[2] == "FALSEHEAD" else g[2], 190) for g in S.GUIDE]

G_ROW0, G_ROW, G_END = 1.6, 3.6, 22.0


def count(s, g):
    """Every integer in s scaled by g (numbers count up as the row appears)."""
    return re.sub(r"\d+", lambda m: str(round(int(m.group()) * g)), s)


def guide(c, t):
    a = E(t, 0.0, 0.6)
    text(c, "Four ways animals disguise,", 60, 120, 52, SERIF_I, INK, a)
    text(c, "and what each one does to AI", 60, 184, 52, SERIF_I, INK, a)
    y = 250
    for k, (name, kind, _, verdict, ev, strength) in enumerate(S.GUIDE):
        t0 = G_ROW0 + k * G_ROW
        ra = E(t, t0, t0 + 0.5)
        if ra > 0:
            c.drawLine(60, y, W - 60, y, M.stroke(RULE, ra, 1.5))
            c.drawImage(
                THUMBS[k],
                60 + (1 - ra) * -30,
                y + 19,
                skia.SamplingOptions(),
                skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), ra)),
            )
            x = 290
            text(c, name, x, y + 62, 38, SERIF_I, INK, ra)
            text(
                c,
                kind,
                x + M.font(SERIF_I, 38).measureText(name) + 16,
                y + 62,
                24,
                SANS,
                DIM,
                ra,
            )
            va = E(t, t0 + 0.6, t0 + 1.1)
            text(
                c,
                verdict,
                x,
                y + 112,
                30,
                SANS_SB,
                BAD_R if verdict.startswith("Fools") else AMBER,
                va,
            )
            ea = E(t, t0 + 1.0, t0 + 1.4)
            ev_t = count(
                ev.replace("SAM 3", "SAM @"), E(t, t0 + 1.0, t0 + 2.4)
            ).replace("SAM @", "SAM 3")
            words, line, ly = ev_t.split(), "", y + 156
            for w_ in words:
                if M.font(SANS, 24).measureText(line + " " + w_) > W - 60 - x:
                    text(c, line.strip(), x, ly, 24, SANS, DIM, ea)
                    line, ly = "", ly + 32
                line += " " + w_
            text(c, line.strip(), x, ly, 24, SANS, DIM, ea)
            text(c, f"evidence: {strength}", W - 60, y + 62, 22, SANS, DIM, va, "right")
        y += 228
    ba = E(t, G_ROW0 + 4 * G_ROW, G_ROW0 + 4 * G_ROW + 0.6)
    c.drawLine(60, y, W - 60, y, M.stroke(RULE, ba, 1.5))
    text(c, "Each kind fools AI in a different way.", 60, y + 62, 34, SANS_SB, INK, ba)
    text(c, S.CREDITS.format(fh="public domain (CC0)"), 60, H - 36, 20, SANS, DIM, ba)


SECS = [
    (
        "Trained on (scored on held-out photos)",
        [
            ("Ant-mimic spider", "“ant”", 70, 13),
            ("Clearwing moth", "“wasp”", 90, 11),
            ("Coral snake mimic", "“coral snake”", 90, 16),
            ("Stick insect", "“twig”", 76, 2),
            ("Dead-leaf mantis", "“dead leaf”", 38, 7),
            ("Dropping spider", "“bird droppings”", 35, 3),
        ],
    ),
    (
        "The real things are still recognized",
        [
            ("Ants", "“ant”", 94, 88),
            ("Coral snakes", "“coral snake”", 97, 87),
            ("Wasps", "“wasp”", 100, 97),
        ],
    ),
    (
        "Never trained on",
        [
            ("Wasp-mimic hoverflies†", "“wasp”", 34, 10),
            ("Viceroy butterfly", "“monarch”", 73, 74),
            ("Stick insect, left out", "“twig”", 76, 33),
        ],
    ),
]
S_T = [
    (2.0, 3.6),
    (7.4, 9.0),
    (11.6, 13.2),
]  # per section: dots appear, dots slide to "after"
S_END = 22.0


SCORE_TITLE = ("Can AI learn to see", "through the disguises?")


def score(c, t):
    a = E(t, 0.0, 0.6)
    text(c, SCORE_TITLE[0], 60, 120, 52, SERIF_I, INK, a)
    text(c, SCORE_TITLE[1], 60, 184, 52, SERIF_I, INK, a)
    text(
        c,
        "Share of photos CLIP calls the disguise, before → after a small add-on is trained",
        60,
        240,
        26,
        SANS,
        DIM,
        a,
    )
    X0, X1 = 620, 1000
    y = 300
    for k in range(0, 101, 25):
        text(c, f"{k}%", X0 + (X1 - X0) * k / 100, y - 14, 20, SANS, DIM, a, "center")
    for (title, rows), (t_in, t_move) in zip(SECS, S_T):
        sa = E(t, t_in - 0.4, t_in + 0.2)
        y += 40
        text(c, title, 60, y, 28, SANS_SB, INK, sa)
        y += 14
        c.drawLine(60, y, X1, y, M.stroke(RULE, sa, 1.5))
        y += 40
        for j, (name, word, b, af) in enumerate(rows):
            ra = E(t, t_in + 0.12 * j, t_in + 0.12 * j + 0.4)
            g = E(t, t_move + 0.12 * j, t_move + 0.12 * j + 1.0)
            text(c, name, 60, y + 8, 26, SANS, INK, ra)
            text(
                c,
                word,
                66 + M.font(SANS, 26).measureText(name),
                y + 8,
                24,
                SERIF_I,
                DIM,
                ra,
            )
            xb = X0 + (X1 - X0) * b / 100
            xa = X0 + (X1 - X0) * (b + (af - b) * g) / 100
            c.drawLine(X0, y, X1, y, M.stroke(RULE, ra, 1))
            good = (af < b - 5) if "recognized" not in title else (af >= b - 10)
            col = DIM if g < 0.5 else (GOOD if good else BAD_R)
            if g > 0:
                c.drawLine(xb, y, xa, y, M.stroke(col, 0.8 * ra, 5))
            c.drawCircle(xb, y, 9, skia.Paint(AntiAlias=True, Color4f=C(DIM, ra)))
            if g > 0:
                c.drawCircle(xa, y, 11, skia.Paint(AntiAlias=True, Color4f=C(col, ra)))
            lab = f"{b}" if g <= 0 else f"{b} → {round(b + (af - b) * g)}"
            text(
                c, lab, X0 - 16, y + 8, 22, SANS_SB, col if g > 0 else DIM, ra, "right"
            )
            y += 50
    fa = E(t, S_T[2][1] + 1.6, S_T[2][1] + 2.2)
    for x, col in ((68, DIM), (190, GOOD), (300, BAD_R)):
        c.drawCircle(x, H - 94, 9, skia.Paint(AntiAlias=True, Color4f=C(col, fa)))
    text(c, "before", 84, H - 86, 22, SANS, DIM, fa)
    text(c, "after", 206, H - 86, 22, SANS, DIM, fa)
    text(c, "not fixed", 316, H - 86, 22, SANS, DIM, fa)
    text(
        c,
        "†Bee-mimic hoverflies were in training",
        60,
        H - 122,
        22,
        SANS,
        DIM,
        fa,
    )
    text(
        c,
        "Photos: each model picks the disguise word or the animal.  Advent of Claude Science",
        60,
        H - 50,
        22,
        SANS,
        DIM,
        fa,
    )


DRAW = {
    "guide": (guide, G_END, "post3_fieldguide.mp4"),
    "score": (score, S_END, "post4_scorecard_anim.mp4"),
}
WHICH = "guide"


def render(t, which):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(M.PAPER))
        DRAW[which][0](c, t)
    return arr[..., :3].copy()


def job(args):
    return render(*args).tobytes()


def encode(which):
    _, dur, out = DRAW[which]
    n = int(dur * FPS)
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            out,
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for b in pool.imap(job, [(i / FPS, which) for i in range(n)], chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit(f"ffmpeg failed on {out}")
    print("wrote", out, n / FPS, "s")


if __name__ == "__main__":
    which = sys.argv[1]
    if len(sys.argv) > 2:
        for s in map(float, sys.argv[2:]):
            Image.fromarray(render(s, which)).save(f"fhvid/{which}_{s:04.1f}.png")
        sys.exit(0)
    for w_ in ["guide", "score"] if which == "both" else [which]:
        encode(w_)
    if which in ("score", "both"):
        # post 4 = animated scorecard, then the octopus clip
        r = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                "post4_scorecard_anim.mp4",
                "-i",
                "post2_octopus.mp4",
                "-filter_complex",
                "[0:v]fps=30,setsar=1[a];[1:v]fps=30,scale=1080:1350,setsar=1[b];[a][b]concat=n=2:v=1[v]",
                "-map",
                "[v]",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-preset",
                "slow",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "post4_fix.mp4",
            ]
        )
        if r.returncode:
            raise SystemExit("concat failed")
        print("wrote post4_fix.mp4")
