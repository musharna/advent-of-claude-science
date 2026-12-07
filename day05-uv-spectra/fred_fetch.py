"""Downloads FReD reflectance CSVs (non-leaf, non-stem records) at 3 s per request; skips files already on
disk. Input: raw/fred/records.csv. Output: raw/fred/csv/<id>.csv, raw/fred/fetch.log.
Usage: python fred_fetch.py"""

import csv
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "raw", "fred", "csv")
URL = "https://reflectance.co.uk/csvdownloader.php?csv={}"

recs = list(csv.DictReader(open(os.path.join(HERE, "raw", "fred", "records.csv"))))
todo = [
    r["id"]
    for r in recs
    if not any(s in r["section"].lower() for s in ("leaf", "stem"))
]
log = open(os.path.join(HERE, "raw", "fred", "fetch.log"), "a")
done = fail = 0
for i in todo:
    path = os.path.join(D, f"{i}.csv")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        continue
    try:
        req = urllib.request.Request(
            URL.format(i), headers={"User-Agent": "research-client"}
        )
        data = urllib.request.urlopen(req, timeout=60).read()
        open(path, "wb").write(data)
        done += 1
    except Exception as e:  # logged, retried on the next run
        fail += 1
        print(i, "failed:", repr(e), file=log, flush=True)
    if (done + fail) % 50 == 0:
        msg = f"{time.strftime('%H:%M:%S')} fetched {done}, failed {fail}, of {len(todo)}"
        print(msg, file=log, flush=True)
        print(msg, flush=True)  # stdout keeps the jobd idle watchdog fed
    time.sleep(3)
print(
    time.strftime("%H:%M:%S"),
    f"finished: fetched {done}, failed {fail}, of {len(todo)}",
    file=log,
    flush=True,
)
