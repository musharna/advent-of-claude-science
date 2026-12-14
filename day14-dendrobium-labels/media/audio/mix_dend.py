"""Mix the music bed and cue-timed sound effects (Part 1's mix.py plus an optional per-cue "db").
In: cues JSON ({duration, cues: [{t, kind, db?}]} or a list), bed wav, sfx_*.wav. Out: mix.wav, <video>_sound.mp4.
Run from this folder: python -s mix_dend.py ../cues_dend.json ../dend.mp4 bed.wav out.mp4  (numpy, soundfile, ffmpeg)"""

import json
import subprocess
import sys

import numpy as np
import soundfile as sf

SR = 44100
# kind substring -> (file, gain dB); first match wins
MAP = [
    ("whoosh_end", None, 0),  # one whoosh per move, placed at its start
    ("callout", "sfx_blip.wav", -18),
    ("numbers", "sfx_pop.wav", -14),
    ("whoosh", "sfx_whoosh_long.wav", -10),
    ("zoom", "sfx_whoosh_long.wav", -10),
    ("snap", "sfx_click.wav", -22),
    ("read", "sfx_click.wav", -22),
    ("tile", "sfx_pop.wav", -18),
    ("letter", "sfx_pop.wav", -18),
    ("bar", "sfx_rise.wav", -20),
    ("reveal", "sfx_chime.wav", -12),
    ("light", "sfx_shimmer.wav", -14),
    ("16", "sfx_shimmer.wav", -14),
    ("punch", "sfx_thump.wav", -10),
]


def load(path):
    x, sr = sf.read(path, always_2d=True, dtype="float32")
    assert sr == SR, (path, sr)
    return x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1)


def main(cues_path, video, bed_path, out):
    cj = json.load(open(cues_path))
    cues = cj["cues"] if isinstance(cj, dict) else cj
    dur = float(cj["duration"]) if isinstance(cj, dict) and "duration" in cj else None
    if dur is None:
        dur = float(
            subprocess.run(["ffmpeg", "-i", video], capture_output=True, text=True)
            .stderr.split("Duration: ")[1]
            .split(",")[0]
            .split(":")[-1]
        ) + 60 * int(
            subprocess.run(["ffmpeg", "-i", video], capture_output=True, text=True)
            .stderr.split("Duration: ")[1]
            .split(":")[1]
        )
    n = int(dur * SR)
    mix = np.zeros((n, 2), np.float32)
    bed = load(bed_path)[:n] * 10 ** (-6 / 20)
    fade = int(2.0 * SR)
    bed[-fade:] *= np.linspace(1, 0, fade)[:, None]
    mix[: len(bed)] += bed
    cache, unmapped, placed = {}, set(), 0
    for c in cues:
        hit = next((m for m in MAP if m[0] in c["kind"].lower()), None)
        if hit is None:
            unmapped.add(c["kind"])
            continue
        f, g = hit[1], hit[2]
        if f is None:
            continue
        s = cache.setdefault(f, load(f))
        i = int(float(c["t"]) * SR)
        if i >= n:
            continue
        seg = s[: n - i] * 10 ** ((g + float(c.get("db", 0))) / 20)
        mix[i : i + len(seg)] += seg
        placed += 1
    if unmapped:
        sys.exit(f"unmapped cue kinds: {sorted(unmapped)}")
    sf.write("mix_raw.wav", mix, SR)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            "mix_raw.wav",
            "-af",
            "loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.79:level=false",
            "-ar",
            str(SR),
            "mix.wav",
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            video,
            "-i",
            "mix.wav",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            out,
        ],
        check=True,
    )
    print(f"placed {placed} cues over {dur:.1f} s -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
