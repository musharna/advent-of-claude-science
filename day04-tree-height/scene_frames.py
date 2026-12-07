"""8 s clip of a Portland park in airborne LiDAR: black sticks (LiDAR height) are shown from the
first frame, orange sticks (height from one photo) grow beside them while the camera turns.
Output: video/scene_pdx_tall.mp4 (1800x1350, 30 fps). usage: scene_frames.py"""

import subprocess
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import render_scene as rs

FPS, SEC = 30, 8
PTS, T = rs.load("pdx_tall")
FT = ImageFont.truetype("fonts/Inter-SemiBold.ttf", 58)
FB = ImageFont.truetype("fonts/Inter-SemiBold.ttf", 50)
TITLE = f"{len(T)} trees in a Portland park, {T.lidar_h.min():.0f} to {T.lidar_h.max():.0f} m tall"


def ease(a, b, s):
    x = min(max((s - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def frame(i):
    s = i / FPS
    scene = rs.render(PTS, T, 5 + 35 * ease(0, SEC, s), 1.0, ease(1.5, 4.5, s))
    im = Image.new("RGB", (rs.WD, rs.HT + 150), (251, 250, 247))
    im.paste(scene, (0, 0))
    d = ImageDraw.Draw(im)
    y = rs.HT + 70
    d.line([(70, y), (120, y)], fill=rs.INK, width=14)
    d.text((138, y), "airborne LiDAR", font=FB, fill=rs.INK, anchor="lm")
    d.line([(620, y), (670, y)], fill=rs.ORANGE, width=14)
    d.text((688, y), "one photo", font=FB, fill=rs.ORANGE, anchor="lm")
    d.text((70, 50), TITLE, font=FT, fill=rs.INK)
    im.save(f"video/frames/{i:04d}.png")


if __name__ == "__main__":
    Path("video/frames").mkdir(parents=True, exist_ok=True)
    for f in Path("video/frames").glob("*.png"):
        f.unlink()
    with Pool(4) as p:
        p.map(frame, range(FPS * SEC))
    out = "video/scene_pdx_tall.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(FPS),
            "-i",
            "video/frames/%04d.png",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            out,
        ],
        check=True,
    )
    print("wrote", out)
