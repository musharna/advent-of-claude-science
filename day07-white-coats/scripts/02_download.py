"""Download medium photos for the manifest from the iNat open-data S3 bucket (~4/s, 2 threads). Usage: python3 -I 02_download.py MANIFEST IMG_DIR"""
import json, sys, time, signal, os, urllib.request, concurrent.futures as cf
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3 * 3600)
man = json.load(open(sys.argv[1])); d = sys.argv[2]; os.makedirs(d, exist_ok=True); H = {"User-Agent": "advent-research/1.0"}
def dl(x):
    p = os.path.join(d, f"{x['photo_id']}.jpg")
    if os.path.exists(p) and os.path.getsize(p) > 1000: return None
    for k in range(3):
        try:
            time.sleep(0.5); b = urllib.request.urlopen(urllib.request.Request(x["url"], headers=H), timeout=60).read()
            assert b[:2] == b"\xff\xd8" or b[:4] == b"\x89PNG", f"not an image: {b[:20]!r}"
            open(p + ".tmp", "wb").write(b); os.replace(p + ".tmp", p); return None
        except Exception as e: err = repr(e)[:150]; time.sleep(3)
    return (x["photo_id"], err)
errs = [e for e in cf.ThreadPoolExecutor(2).map(dl, man) if e]
print(f"{len(man)} photos, {len(errs)} failed", errs[:10])
if len(errs) > 0.02 * len(man): sys.exit("FAIL: >2% downloads failed")
