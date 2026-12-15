"""Post 2 animation: hairstreaks' fake heads vs SAM 3's "butterfly head" box. Three misses (red box on the tail end,
then the real head in blue), one relative it got right, then the rates (panel5/fh.txt sam_call) and credits.
Inputs fh/boxes.csv, fh/cands.csv, panel5 photos; real-head boxes placed by hand, sides match both blind label passes.
Output post2_falsehead.mp4 (silent, 1080x1350, 30 fps). Usage: .venv-video/bin/python -I post2_falsehead_anim.py [t ...]"""

import csv
import multiprocessing as mp
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import skia
from PIL import Image, ImageOps

import masquerade as M

W, H, FPS, E, C, text, stroke = M.W, M.H, M.FPS, M.E, M.C, M.text, M.stroke
BLUE, RED = (46, 104, 170), M.BAD_R
P5 = "/home/mjarnold/advent-work/mimics/panel5/"
B = {r["file"]: r for r in csv.DictReader(open("fh/boxes.csv"))}
CA = {r["file"]: r for r in csv.DictReader(open("fh/cands.csv"))}
# (file, real-head box in the <=1024 px thumbnail, or None when SAM 3's box is on the real head)
SHOTS = [
    ("photos/false_head/mimic/Arawacus/255987612_458862783.jpg", (678, 478, 745, 548)),
    ("photos/false_head/mimic/Calycopis/18922175_29004044.jpg", (293, 465, 362, 540)),
    (
        "photos/false_head/mimic/Strymon_melinus/135831438_231732886.jpg",
        (193, 532, 253, 600),
    ),
    ("photos/false_head/relative/Polyommatus_icarus/216738162_383346784.jpg", None),
]
PX, PY, PW, PH = 60, 250, 960, 720
T_P0, DUR = 5.5, 5.5
T_ST = T_P0 + 4 * DUR
T_CR, T_STOP = T_ST + 7.5, T_ST + 12.0


def load(f, real):
    im = Image.open(P5 + f).convert("RGB")
    im.thumbnail((1024, 1024))
    im = ImageOps.autocontrast(im, cutoff=0.5)
    r = B[f]
    bx = [float(r[k]) for k in ("bx0", "by0", "bx1", "by1")]
    hd = [float(r[k]) for k in ("hdx0", "hdy0", "hdx1", "hdy1")]
    # 4:3 crop holding the butterfly box with a margin, clamped to the photo
    cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    cw = max((bx[2] - bx[0]) * 1.15, (bx[3] - bx[1]) * 1.15 * PW / PH)
    cw = min(cw, im.width, im.height * PW / PH)
    ch = cw * PH / PW
    l = min(max(cx - cw / 2, 0), im.width - cw)
    t = min(max(cy - ch / 2, 0), im.height - ch)
    s = PW / cw
    pic = np.asarray(
        im.crop((int(l), int(t), int(l + cw), int(t + ch))).resize(
            (PW, PH), Image.LANCZOS
        )
    )

    def m(b):
        return (
            None
            if b is None
            else [
                PX + (b[0] - l) * s,
                PY + (b[1] - t) * s,
                PX + (b[2] - l) * s,
                PY + (b[3] - t) * s,
            ]
        )

    cr = CA[f]["credit"].replace("(c) ", "").replace(", some rights reserved", "")
    cr = cr.replace("no rights reserved", "public domain (CC0)")
    return dict(
        img=M.sk(np.dstack([pic, np.full((PH, PW), 255)])),
        ai=m(hd),
        real=m(real),
        species=CA[f]["species"],
        credit=cr,
    )


SH = [load(f, r) for f, r in SHOTS]


def trace(c, b, frac, col, a):
    """Rectangle drawn on as a stroke running round its perimeter."""
    if frac <= 0 or a <= 0:
        return
    x0, y0, x1, y1 = b
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    seg = [
        abs(pts[k + 1][0] - pts[k][0]) + abs(pts[k + 1][1] - pts[k][1])
        for k in range(4)
    ]
    left = frac * sum(seg)
    p = skia.Path()
    p.moveTo(*pts[0])
    for k in range(4):
        u = min(left / seg[k], 1.0)
        p.lineTo(
            pts[k][0] + (pts[k + 1][0] - pts[k][0]) * u,
            pts[k][1] + (pts[k + 1][1] - pts[k][1]) * u,
        )
        left -= seg[k]
        if left <= 0:
            break
    c.drawPath(p, stroke(col, a, 5))


def label(c, b, s, col, a):
    if a <= 0.003:
        return
    lw = M.font(M.SANS_SB, 28).measureText(s) + 20
    lx = min(max(b[0], PX), PX + PW - lw)
    ly = b[1] - 46 if b[1] - 46 > PY else b[3] + 6
    c.drawRect(
        skia.Rect.MakeXYWH(lx, ly, lw, 40),
        skia.Paint(AntiAlias=True, Color4f=C(col, a)),
    )
    text(c, s, lx + 10, ly + 29, 28, M.SANS_SB, (255, 255, 255), a)


def title(c, t):
    a = E(t, 0.0, 0.6) * (1 - E(t, T_P0 - 0.6, T_P0 - 0.1))
    text(
        c, "Hairstreak butterflies grow", W / 2, 470, 58, M.SERIF_I, M.INK, a, "center"
    )
    text(
        c, "a fake head on their tails,", W / 2, 542, 58, M.SERIF_I, M.INK, a, "center"
    )
    text(
        c,
        "so birds strike the wrong end.",
        W / 2,
        614,
        58,
        M.SERIF_I,
        M.INK,
        a,
        "center",
    )
    sa = a * E(t, 1.4, 2.0)
    text(c, "Does AI fall for it too?", W / 2, 760, 46, M.SERIF_I, RED, sa, "center")
    text(
        c,
        "SAM 3, an AI that finds things in photos,",
        W / 2,
        880,
        32,
        M.SANS,
        M.DIM,
        sa,
        "center",
    )
    text(
        c,
        "was asked to box the “butterfly head”",
        W / 2,
        926,
        32,
        M.SANS,
        M.DIM,
        sa,
        "center",
    )


def plate(c, t, i):
    u = t - (T_P0 + i * DUR)
    if u < 0 or u > DUR:
        return
    S = SH[i]
    rel = S["real"] is None
    a = E(u, 0.0, 0.4) * (1 - E(u, DUR - 0.4, DUR))
    text(c, f"{i + 1} of 4", PX, 120, 30, M.SANS_SB, M.DIM, a)
    head = "A relative without a fake head" if rel else "Where is the head?"
    text(c, head, PX, 186, 48, M.SERIF_I, M.INK, a)
    text(c, S["species"], PX + PW, 186, 30, M.SERIF_I, M.DIM, a, "right")
    c.drawImage(
        S["img"],
        PX,
        PY,
        skia.SamplingOptions(),
        skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a)),
    )
    c.drawRect(skia.Rect.MakeXYWH(PX, PY, PW, PH), stroke(M.INK, a * 0.35, 1.5))
    ai_col = BLUE if rel else RED
    trace(c, S["ai"], E(u, 0.9, 1.7), ai_col, a)
    label(c, S["ai"], "AI: “head”" + (" ✓" if rel else ""), ai_col, a * E(u, 1.5, 1.9))
    y = PY + PH + 70
    if rel:
        text(
            c,
            "No fake head here, and SAM 3 boxes the real one.",
            PX,
            y,
            34,
            M.SANS_SB,
            M.INK,
            a * E(u, 2.0, 2.5),
        )
        return
    trace(c, S["real"], E(u, 2.7, 3.4), BLUE, a)
    label(c, S["real"], "real head", BLUE, a * E(u, 3.2, 3.6))
    text(
        c,
        "Red: SAM 3’s “head”, on the tail end.",
        PX,
        y,
        34,
        M.SANS_SB,
        RED,
        a * E(u, 1.8, 2.3),
    )
    text(
        c,
        "Blue: the real head, with the eyes and antennae.",
        PX,
        y + 52,
        34,
        M.SANS_SB,
        BLUE,
        a * E(u, 3.3, 3.8),
    )
    text(
        c,
        "Picked from its misses; most photos it gets right.",
        PX,
        y + 120,
        26,
        M.SANS,
        M.DIM,
        a,
    )


def stats(c, t):
    a = E(t, T_ST, T_ST + 0.5) * (1 - E(t, T_CR - 0.4, T_CR))
    if a <= 0:
        return
    text(c, "How often SAM 3 boxes", W / 2, 300, 52, M.SERIF_I, M.INK, a, "center")
    text(c, "the wrong end as the head", W / 2, 368, 52, M.SERIF_I, M.INK, a, "center")
    rows = [
        ("Hairstreaks with a fake head", 28, 93, RED),
        ("Relatives without one", 5, 77, BLUE),
    ]
    for k, (name, pct, n, col) in enumerate(rows):
        y = 500 + k * 190
        g = E(t, T_ST + 0.6 + 0.5 * k, T_ST + 1.8 + 0.5 * k)
        text(c, name, 100, y, 34, M.SANS_SB, M.INK, a)
        text(c, f"{n} iNaturalist photos", 100, y + 40, 26, M.SANS, M.DIM, a)
        bw = 760 * pct / 100 * g
        c.drawRect(
            skia.Rect.MakeXYWH(100, y + 62, 760, 56),
            skia.Paint(AntiAlias=True, Color4f=C(M.RULE, a * 0.5)),
        )
        c.drawRect(
            skia.Rect.MakeXYWH(100, y + 62, bw, 56),
            skia.Paint(AntiAlias=True, Color4f=C(col, a)),
        )
        text(c, f"{round(pct * g)}%", 100 + bw + 16, y + 104, 44, M.SANS_B, col, a)
    na = a * E(t, T_ST + 2.6, T_ST + 3.2)
    notes = [
        "Real head side marked in two blind passes by Claude.",
        "Suggestive, not settled: the gap fell just short",
        "of the bar I set before testing.",
    ]
    for k, s in enumerate(notes):
        text(c, s, W / 2, 960 + k * 44, 30, M.SANS, M.DIM, na, "center")


def credits(c, t):
    a = E(t, T_CR, T_CR + 0.5)
    if a <= 0:
        return
    text(c, "Photos (iNaturalist)", W / 2, 520, 34, M.SERIF_I, M.INK, a, "center")
    for k, S in enumerate(SH):
        text(
            c,
            f"{S['species']} — {S['credit']}",
            W / 2,
            590 + k * 46,
            27,
            M.SANS,
            M.DIM,
            a,
            "center",
        )
    text(c, "Advent of Claude Science", W / 2, 860, 26, M.SANS_SB, M.DIM, a, "center")


def render(t):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(M.PAPER))
        title(c, t)
        for i in range(4):
            plate(c, t, i)
        stats(c, t)
        credits(c, t)
    return arr[..., :3].copy()


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s)).save(f"fhvid/still_{s:04.1f}.png")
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
            "post2_falsehead.mp4",
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for b in pool.imap(job, range(n), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    ff.wait()
    print("wrote post2_falsehead.mp4", n, "frames", n / FPS, "s")
