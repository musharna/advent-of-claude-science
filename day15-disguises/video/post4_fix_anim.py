"""Post 4 animation: three held-out photos whose CLIP call flips from the disguise word to the animal after the fix
(fixed/v4_calls_clip_l14.csv: zero True, cv False), then the scorecard (post34_anim.score), then an end card.
Output post4_fix.mp4 (1080x1350, 30 fps). Usage: .venv-video/bin/python -I post4_fix_anim.py [t ...]"""

import multiprocessing as mp
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import skia
from PIL import Image, ImageOps

import masquerade as M
import post34_anim as P34

W, H, FPS, E, C, text = M.W, M.H, M.FPS, M.E, M.C, M.text
INK, DIM, RED = M.INK, M.DIM, M.BAD_R
BLUE = (46, 104, 170)
D8 = "/home/mjarnold/advent-of-claude-science/day08-mimics/panel/"
ROWS = [  # photo, species, disguise word, animal word, credit
    (
        D8 + "photos/ant_spider/mimic/Myrmarachne/145272196_249515379.jpg",
        "Myrmarachne jacksoni",
        "an ant",
        "a spider",
        "Wildan R. Ardani (CC BY)",
    ),
    (
        D8 + "photos/clearwing/mimic/Sesia/200092115_352960639.jpg",
        "Sesia apiformis",
        "a wasp",
        "a moth",
        "Sylvain Montagner (CC BY)",
    ),
    (
        "pick/twig_stick.jpg",
        "Clitarchus hookeri",
        "a twig",
        "an insect",
        "Lisa Bennett (CC BY)",
    ),
]
PW_, PH_, X0, Y0, GAP = 640, 300, 60, 270, 30
T_SC = 9.5
T_END = T_SC + 21.0
T_STOP = T_END + 5.5


def photo(path):
    if path.startswith("pick/"):  # the masquerade plate, cropped around the insect
        a = M.PL["twig_stick"]["img"].toarray()[..., :3]
        im = Image.fromarray(a).resize(
            (PW_, int(PW_ * a.shape[0] / a.shape[1])), Image.LANCZOS
        )
        top = (im.height - PH_) // 2
        im = im.crop((0, top, PW_, top + PH_))
    else:
        im = ImageOps.fit(
            ImageOps.autocontrast(Image.open(path).convert("RGB"), cutoff=0.5),
            (PW_, PH_),
            Image.LANCZOS,
        )
    return M.sk(np.dstack([np.asarray(im), np.full((PH_, PW_), 255)]))


IMGS = [photo(r[0]) for r in ROWS]


def intro(c, t):
    a = E(t, 0.0, 0.6) * (1 - E(t, T_SC - 0.5, T_SC - 0.1))
    if a <= 0:
        return
    text(c, "Can AI learn to see", 60, 120, 52, M.SERIF_I, INK, a)
    text(c, "through the disguises?", 60, 184, 52, M.SERIF_I, INK, a)
    text(
        c,
        "A small add-on to CLIP, trained on disguised animals, tested on new photos",
        60,
        232,
        24,
        M.SANS,
        DIM,
        a * E(t, 0.5, 1.0),
    )
    for k, (_, sp, word, animal, _) in enumerate(ROWS):
        y = Y0 + k * (PH_ + GAP)
        ka = a * E(t, 0.8 + 0.3 * k, 1.3 + 0.3 * k)
        c.drawImage(
            IMGS[k],
            X0,
            y,
            skia.SamplingOptions(),
            skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), ka)),
        )
        sw = M.font(M.SERIF_I, 24).measureText(sp) + 20
        c.drawRect(
            skia.Rect.MakeXYWH(X0, y + PH_ - 38, sw, 38),
            skia.Paint(AntiAlias=True, Color4f=C((0, 0, 0), 0.55 * ka)),
        )
        text(c, sp, X0 + 10, y + PH_ - 11, 24, M.SERIF_I, (255, 255, 255), ka)
        t_f = 4.2 + 0.35 * k
        f = 1.0 if t < t_f else np.cos(np.pi * E(t, t_f, t_f + 0.6))
        tx, ty = X0 + PW_ + 180, y + PH_ / 2
        if f > 0:
            M.tag(c, tx, ty, "CLIP says", f"“{word}”", RED, ka, f, -3, 0.85)
        else:
            M.tag(c, tx, ty, "after the fix", f"“{animal}”", BLUE, ka, -f, -3, 0.85)
    na = a * E(t, 5.6, 6.2)
    text(
        c,
        "None of these three photos was used in training.",
        60,
        Y0 + 3 * (PH_ + GAP) + 20,
        28,
        M.SANS_SB,
        INK,
        na,
    )
    text(
        c,
        "Photos (iNaturalist): " + "; ".join(r[4] for r in ROWS),
        60,
        H - 30,
        20,
        M.SANS,
        DIM,
        a,
    )


P34.SCORE_TITLE = ("Before and after,", "across the disguises")


def render(t):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(M.PAPER))
        intro(c, t)
        if T_SC <= t < T_END:
            P34.score(c, t - T_SC)
            fo = E(t, T_END - 0.5, T_END)
            c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color4f=C(M.PAPER, fo)))
        end_card(c, t)
    return arr[..., :3].copy()


def end_card(c, t):
    a = E(t, T_END, T_END + 0.5)
    if a <= 0:
        return
    text(
        c,
        "It fixes the disguises it was shown.",
        W / 2,
        560,
        48,
        M.SERIF_I,
        INK,
        a,
        "center",
    )
    text(
        c,
        "New ones: partly, or not at all.",
        W / 2,
        630,
        48,
        M.SERIF_I,
        INK,
        a * E(t, T_END + 0.6, T_END + 1.1),
        "center",
    )
    sa = a * E(t, T_END + 1.4, T_END + 1.9)
    text(
        c,
        "Stick insects left out of training: “twig” 76% → 33%",
        W / 2,
        750,
        30,
        M.SANS,
        DIM,
        sa,
        "center",
    )
    text(
        c,
        "Viceroy butterflies, never trained on: “monarch” 73% → 74%",
        W / 2,
        796,
        30,
        M.SANS,
        DIM,
        sa,
        "center",
    )
    text(c, "Advent of Claude Science", W / 2, 1240, 26, M.SANS_SB, DIM, a, "center")


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s)).save(f"fhvid/p4_{s:04.1f}.png")
        sys.exit(0)
    n = int(T_STOP * FPS)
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
            "post4_fix.mp4",
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for b in pool.imap(job, range(n), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print("wrote post4_fix.mp4", T_STOP, "s")
