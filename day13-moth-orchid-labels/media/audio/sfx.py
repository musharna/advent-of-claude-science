"""Synthesized sound effects for the video: chime, shimmer, pop, rise, thump (44.1 kHz stereo wav).
sfx_whoosh_long/whoosh/click/blip.wav come from asset-gen's `asset-audio sfx` (oscillator/noise synthesis).
Run from media/audio/: python -I sfx.py  (numpy, scipy, soundfile)"""

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter

SR = 44100


def env(n, a=0.005, r=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def save(name, x):
    x = x / np.max(np.abs(x)) * 0.89
    sf.write(name, np.stack([x, x], 1).astype(np.float32), SR)


rng = np.random.default_rng(1)
# reveal chime: bell partials around D6
n = int(2.5 * SR)
t = np.arange(n) / SR
x = np.zeros(n)
for f, a, r in [
    (1174.7, 1, 0.9),
    (1760, 0.5, 0.7),
    (2349.3, 0.35, 0.5),
    (2959.96, 0.2, 0.4),
    (587.3, 0.4, 1.2),
]:
    x += a * np.sin(2 * np.pi * f * t) * env(n, 0.002, r)
save("sfx_chime.wav", x)
# shimmer: soft high partials with random onsets
n = int(2.0 * SR)
x = np.zeros(n)
for i in range(24):
    f = rng.choice([1174.7, 1480, 1760, 2349.3, 2960, 3520])
    o = int(rng.uniform(0, 1.2) * SR)
    m = n - o
    tt = np.arange(m) / SR
    x[o:] += 0.3 * np.sin(2 * np.pi * f * tt) * env(m, 0.01, 0.35)
save("sfx_shimmer.wav", x)
# pop: short falling blip
n = int(0.12 * SR)
t = np.arange(n) / SR
f = 900 * np.exp(-t * 12) + 500
save("sfx_pop.wav", np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.03))
# rise: band-passed noise sweeping up over 1.2 s
n = int(1.2 * SR)
t = np.arange(n) / SR
noise = rng.standard_normal(n)
out = np.zeros(n)
step = 2205
for i in range(0, n, step):
    fc = 300 + 3000 * (i / n) ** 2
    b, a = butter(2, [fc * 0.7 / (SR / 2), min(0.99, fc * 1.3 / (SR / 2))], "band")
    out[i : i + step] = lfilter(b, a, noise[i : i + step])
save("sfx_rise.wav", out * (t / t[-1]) ** 1.5)
# thump: low falling sine with a noise click
n = int(1.0 * SR)
t = np.arange(n) / SR
f = 110 * np.exp(-t * 6) + 45
x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(
    n, 0.002, 0.25
) + 0.15 * rng.standard_normal(n) * env(n, 0.001, 0.02)
save("sfx_thump.wav", x)
print("ok")
