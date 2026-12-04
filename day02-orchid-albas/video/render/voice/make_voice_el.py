"""Day 2 narration with ElevenLabs Eleven v4 (voice Brian), one call for the whole script so intonation runs across lines.
Character timestamps -> each caption's start/end in the audio -> ../warp.json (video time -> design time) + voice_el.wav.
Captions come from SCRIPT in ../explainer_day2f.py; SPEAK maps on-screen text to spoken text (IPA in /slashes/).
Key: ELEVENLABS_API_KEY in ~/.config/secrets/api-keys.env (text-to-speech permission only). Cached in el_cache/."""

import ast
import base64
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(600)
VOICE, MODEL = "nPczCjzI2devNBz1zQrb", "eleven_v4"  # Brian (picked by Jaret 12-04)
SRC = "../explainer_day2f.py"
SPEAK = [
    (r"\*?C\. acaule\*? f\. \*?albiflorum\*?", "Cypripedium acaule forma albiflorum"),
    (r"Cypripedium", "/ˌsɪprɪˈpiːdiəm/"),
    (r"\bacaule\b", "/əˈkɔːli/"),
    (r"\balbiflorum\b", "/ˌælbɪˈflɔːrəm/"),
    (r"\bmacranthos\b", "/məˈkrænθəs/"),
    (r"SAM 3", "Sam three"),
    (r"\*", ""),
]


def speak(s):
    for a, b in SPEAK:
        s = re.sub(a, b, s)
    return s


# captions exactly as the renderer splits them
tree = ast.parse(open(SRC).read())
SCRIPT = next(
    [tuple(ast.literal_eval(e)) for e in n.value.elts]
    for n in tree.body
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SCRIPT"
)
CAPS = []
for a_, b_, line in SCRIPT:
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z])", line)
    tot = sum(len(x) for x in sents)
    t_ = a_
    for x in sents:
        d_ = (b_ - a_) * len(x) / tot
        CAPS.append((round(t_, 3), round(t_ + d_, 3), x))
        t_ += d_
# one string; paragraph breaks between script lines, spaces between sentences of a line
parts, spans, pos, k = [], [], 0, 0
for li, (a_, b_, line) in enumerate(SCRIPT):
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z])", line)
    for si, x in enumerate(sents):
        sx = speak(x)
        sep = "" if pos == 0 else ("\n\n" if si == 0 else " ")
        parts.append(sep + sx)
        start = pos + len(sep)
        spans.append((start, start + len(sx)))
        pos = start + len(sx)
        k += 1
TEXT = "".join(parts)
assert len(spans) == len(CAPS)
print(len(TEXT), "characters")
os.makedirs("el_cache", exist_ok=True)
key = hashlib.md5(f"{VOICE}|{MODEL}|{TEXT}".encode()).hexdigest()[:16]
cf = f"el_cache/{key}.json"
# a cached take whose text starts with TEXT (a later line was cut) is reused and trimmed: no new characters billed
for p in sorted(os.listdir("el_cache")):
    if not os.path.exists(cf) and "".join(json.load(open(f"el_cache/{p}"))["alignment"]["characters"]).startswith(TEXT):
        cf = f"el_cache/{p}"
        print("reusing", cf)
if not os.path.exists(cf):
    K = None
    for ln in open(os.path.expanduser("~/.config/secrets/api-keys.env")):
        m = re.match(r"^(?:export )?ELEVENLABS_API_KEY=[\"']?([^\"'\s#]+)", ln)
        if m:
            K = m.group(1)
    assert K, "ELEVENLABS_API_KEY not found"
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
        data=json.dumps({"text": TEXT, "model_id": MODEL}).encode(),
        headers={"xi-api-key": K, "Content-Type": "application/json"},
    )
    json.dump(json.load(urllib.request.urlopen(req, timeout=300)), open(cf, "w"))
D = json.load(open(cf))
open("voice_el.mp3", "wb").write(base64.b64decode(D["audio_base64"]))
al = D["alignment"]
chars = "".join(al["characters"])
assert chars.startswith(TEXT), "alignment text differs from request"
st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
CUT = None
if len(chars) > len(TEXT):  # trim the audio between the last kept word and the next spoken one
    nxt = next(i for i in range(len(TEXT), len(chars)) if not chars[i].isspace())
    # character times are coarse at line breaks, so cut in the middle of the real silence (<-60 dB) found in the audio
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         input=base64.b64decode(D["audio_base64"]), capture_output=True, check=True).stdout
    y = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    w = 320; db = 20 * np.log10(np.sqrt(np.convolve(y**2, np.ones(w) / w, "valid")[::w]) + 1e-9)
    lo, hi = int((en[len(TEXT) - 1] - 1.2) * 50), int((st[nxt] + 0.6) * 50)
    quiet = [i for i in range(lo, hi) if db[i] < -60]
    runs, cur = [], []
    for i in quiet:
        if cur and i != cur[-1] + 1: runs.append(cur); cur = []
        cur.append(i)
    runs.append(cur)
    best = max(runs, key=len)
    assert len(best) >= 15, f"no 0.3 s silence before the cut line ({len(best) / 50:.2f} s)"
    CUT = (best[0] + best[-1]) / 2 / 50
    print(f"cut at {CUT:.2f} s, silence {best[0] / 50:.2f}-{best[-1] / 50:.2f} s")
    chars, st, en = chars[: len(TEXT)], st[: len(TEXT)], en[: len(TEXT)]


def tspan(a, b):
    idx = [i for i in range(a, b) if not chars[i].isspace()]
    return st[idx[0]], en[idx[-1]]


times = [tspan(a, b) for a, b in spans]
LEAD, TAIL = (
    0.6,
    3.5,
)  # video starts LEAD s before speech; credits hold TAIL s after the last word
V = [0.0] + [LEAD + s0 - 0.15 for s0, _ in times]
Dd = [0.0] + [c[0] for c in CAPS]
# last line's span ends 0.6 s after its last word; the lit gallery map (design 60.8-63.4) then holds HOLD s, credits TAIL s
HOLD = 3.6
end_v = LEAD + (min(times[-1][1], CUT) if CUT else times[-1][1]) + 0.6
V += [end_v, end_v + HOLD, end_v + HOLD + TAIL]
Dd += [SCRIPT[-1][1], 63.4, 66.0]
assert all(b > a for a, b in zip(V, V[1:])), "non-monotonic anchors"
total = V[-1]
json.dump(
    {
        "anchors": [[round(v, 3), d] for v, d in zip(V, Dd)],
        "total": round(total, 3),
        "out": "day2f_voiced_silent.mp4",
    },
    open("../warp.json", "w"),
    indent=1,
)
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-i",
        "voice_el.mp3",
        "-af",
        (f"atrim=end={CUT:.3f}," if CUT else "") + f"adelay={int(LEAD * 1000)}:all=1,apad=whole_dur={total}",
        "-ar",
        "48000",
        "voice_el.wav",
    ],
    check=True,
)
for (s0, s1), (a_, b_, x) in zip(times, CAPS):
    print(f"{LEAD + s0:6.2f}-{LEAD + s1:6.2f}s  design {a_:5.1f}  {x[:70]}")
# captions shorter than their design span: report the stretch factor (animations run faster when < 1)
for i in range(len(CAPS) - 1):
    r = (V[i + 2] - V[i + 1]) / (Dd[i + 2] - Dd[i + 1])
    if r < 0.6:
        print(f"  fast: caption {i} plays at {1 / r:.1f}x design speed")
print(f"TOTAL {total:.1f} s")
