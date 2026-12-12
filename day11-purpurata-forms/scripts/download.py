"""Download 640-px Flickr images (url_z) for manifest rows to the bulk dir; resumable; 0.7 s between requests.
Usage: python3 scripts/download.py data/manifest.csv"""

import csv
import os
import signal
import sys
import time
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3 * 3600)
BULK = "/mnt/c/advent-bulk/purpurata"
rows = list(csv.DictReader(open(sys.argv[1])))
if len(sys.argv) > 2 and sys.argv[2] == "rev":
    rows = rows[::-1]  # second worker from the other end
bad = []
for i, r in enumerate(rows):
    p = f"{BULK}/{r['id']}.jpg"
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        continue
    try:
        b = urllib.request.urlopen(
            urllib.request.Request(
                r["url"], headers={"User-Agent": "research-download/0.1"}
            ),
            timeout=40,
        ).read()
        if len(b) < 1000:
            raise ValueError(f"short body {len(b)}")
        open(f"{p}.{os.getpid()}.part", "wb").write(b)
        os.replace(f"{p}.{os.getpid()}.part", p)
    except Exception as e:
        bad.append((r["id"], repr(e)[:80]))
    time.sleep(0.7)
    if i % 200 == 0:
        print(i, len(rows), "bad", len(bad), flush=True)
print(f"DOWNLOAD_DONE {len(rows)} bad {len(bad)} {bad[:5]}", flush=True)
if len(bad) > 0.02 * len(rows):
    sys.exit("FAIL: >2% failed downloads")
