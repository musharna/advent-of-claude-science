"""Download photos politely (usage: download.py DIR, needs DIR/meta/manifest.json). open-data bucket: 2 workers, 1.0 s apart each; static: 1 worker, 1.0 s.
Writes images/<obs_id>.jpg, verifies with PIL, writes download_report.json. Re-runnable (skips verified files)."""
import json, os, signal, sys, threading, time, urllib.request, queue
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (print("aborting: walltime guard", flush=True), os._exit(2))); signal.alarm(3 * 3600)
H = sys.argv[1]; os.makedirs(f"{H}/images", exist_ok=True)  # parameterized copy of holdout download.py
man = [m for m in json.load(open(f"{H}/meta/manifest.json")) if m["set"] != "skip"]
UA = {"User-Agent": "orchid-holdout-eval/0.1"}
ok, fail, lock, done = [], [], threading.Lock(), [0]

def good(p):
    try:
        with Image.open(p) as im: im.verify()
        return True
    except Exception: return False

def worker(q):
    while True:
        try: m = q.get_nowait()
        except queue.Empty: return
        p = f"{H}/images/{m['obs_id']}.jpg"
        if not (os.path.exists(p) and good(p)):
            err = None
            for a in range(3):
                try:
                    data = urllib.request.urlopen(urllib.request.Request(m["url_large"], headers=UA), timeout=60).read()
                    open(p + ".part", "wb").write(data); os.replace(p + ".part", p)
                    if good(p): err = None; break
                    err = "PIL verify failed"
                except Exception as e:
                    err = repr(e)
                    if "403" in err or "404" in err: break
                time.sleep(5 * (a + 1))
            time.sleep(1.0)
        else:
            err = None
        with lock:
            (fail if err else ok).append({"obs_id": m["obs_id"], "err": err} if err else m["obs_id"])
            done[0] += 1
            if done[0] % 100 == 0: print(f"{time.strftime('%H:%M:%S')} {done[0]}/{len(man)} ok {len(ok)} fail {len(fail)}", flush=True)

opn = queue.Queue(); sta = queue.Queue()
for m in man: (opn if "inaturalist-open-data" in m["url_large"] else sta).put(m)
print(f"open-data {opn.qsize()} static {sta.qsize()}", flush=True)
ts = [threading.Thread(target=worker, args=(opn,)) for _ in range(2)] + [threading.Thread(target=worker, args=(sta,))]
[t.start() for t in ts]; [t.join() for t in ts]
json.dump({"ok": len(ok), "fail": fail, "n": len(man)}, open(f"{H}/meta/download_report.json", "w"), indent=1)
print(f"DONE ok {len(ok)} fail {len(fail)} of {len(man)}", flush=True)
