"""Flickr API metadata harvest (no images) for C. purpurata / C. intermedia text queries.
Slices by upload date so each slice is under Flickr's 4,000-result cap. 1.5 s between calls.
Usage: python3 scripts/harvest.py OUT.jsonl QUERY [QUERY ...]"""

import json
import os
import signal
import sys
import time
import urllib.parse
import urllib.request

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
KEY = os.environ["FLICKR_API_KEY"]  # your Flickr API key
API = "https://api.flickr.com/services/rest?"
EXTRAS = "license,owner_name,tags,machine_tags,description,date_taken,date_upload,url_z,url_n,o_dims"


def call(**p):
    p.update(api_key=KEY, format="json", nojsoncallback=1)
    for attempt in range(4):
        time.sleep(1.5)
        try:
            d = json.load(
                urllib.request.urlopen(API + urllib.parse.urlencode(p), timeout=40)
            )
        except Exception as e:
            sys.stderr.write(f"retry {attempt}: {e!r}\n")
            time.sleep(10)
            continue
        if d.get("stat") != "ok":
            raise RuntimeError(f"flickr error {d}")
        return d
    raise RuntimeError(f"flickr unreachable for {p.get('text')}")


def search(q, lo, hi, page, per=1):
    return call(
        method="flickr.photos.search",
        text=q,
        min_upload_date=lo,
        max_upload_date=hi,
        content_type=1,
        media="photos",
        per_page=per,
        page=page,
        extras=EXTRAS,
        sort="date-posted-asc",
    )["photos"]


def slices(q, lo, hi):
    tot = int(search(q, lo, hi, 1)["total"])
    if tot <= 3500 or hi - lo < 86400 * 7:
        return [(lo, hi, tot)]
    mid = (lo + hi) // 2
    return slices(q, lo, mid) + slices(q, mid + 1, hi)


out, seen = open(sys.argv[1], "a"), set()
for q in sys.argv[2:]:
    n = 0
    for lo, hi, tot in slices(q, 946684800, int(time.time())):
        if tot == 0:
            continue
        for page in range(1, tot // 500 + 2):
            ph = search(q, lo, hi, page, 500)["photo"]
            for x in ph:
                x["query"] = q
                out.write(json.dumps(x) + "\n")
                n += 1
            if len(ph) < 500:
                break
    out.flush()
    print(f"{q}: {n} records", flush=True)
