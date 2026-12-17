# Shared fetch helpers for panel6 (PREREG.md): skip-list of used observations, rate-limited GET (>= 2 s per request).
import json, sys, time, urllib.request
import pandas as pd
A, M = "/home/mjarnold/advent-of-claude-science", "/home/mjarnold/advent-work/mimics"
OLD = set()
for f in (f"{A}/day08-mimics/panel/photos.csv", f"{A}/day08-mimics/hoverflies/photos.csv", f"{A}/day06-bee-orchids/photos.csv",
          f"{A}/day06-bee-orchids/heldout.csv", f"{M}/fixed/photos.csv", f"{M}/panel2/photos.csv", f"{M}/panel3/photos.csv",
          f"{M}/panel4/photos.csv", f"{M}/panel5/photos.csv", f"{M}/sweep/photos1.csv", f"{M}/sweep/photos2_all.csv"):
    OLD |= set(pd.read_csv(f).obs.astype(str))
UA = {"User-Agent": "advent-science-fetch/0.1"}


def get(url, raw=False, tries=5):
    for k in range(tries):
        try:
            time.sleep(2.0)
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            return b if raw else json.loads(b)
        except Exception as e:
            sys.stderr.write(f"retry {k} {url[:100]} {e}\n"); time.sleep(10 * (k + 1))
    raise RuntimeError(url)
