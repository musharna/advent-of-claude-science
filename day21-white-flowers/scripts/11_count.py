"""Count reads per gene class. Streams the first N reads of read 1 from ENA and runs diamond on them.
In: runs.tsv (species, group, label, run, url). Out: hits/<run>.tsv, hits/<run>.n (reads used). Restartable.
Run: python3 -I 11_count.py <workdir> <diamond> <reads> [downloads at once] [diamond threads]"""
import concurrent.futures as cf, gzip, os, subprocess, sys, tempfile, threading, time, urllib.request
W, DM, N = sys.argv[1], sys.argv[2], int(sys.argv[3])
DL = int(sys.argv[4]) if len(sys.argv) > 4 else 4
TH = int(sys.argv[5]) if len(sys.argv) > 5 else 4
OUT = f'{W}/hits' if N == 1_000_000 else f'{W}/hits_{N // 1_000_000}M'
os.makedirs(OUT, exist_ok=True)
SCRATCH = tempfile.mkdtemp(prefix='day21_')
rows = [l.rstrip('\n').split('\t') for l in open(f'{W}/runs.tsv')]
failed, lock = [], threading.Lock()

def fetch(run, url):
    fa = f'{SCRATCH}/{run}.fa'
    for attempt in range(4):
        try:
            req = urllib.request.Request('https://' + url, headers={'User-Agent': 'research-script'})
            n = 0
            with urllib.request.urlopen(req, timeout=60) as r, gzip.open(r, 'rt', errors='replace') as g, open(fa, 'w') as o:
                while n < N:
                    head = g.readline()
                    if not head:
                        break
                    seq = g.readline()
                    g.readline(); g.readline()
                    o.write(f'>{n}\n{seq}')
                    n += 1
            if n < 100_000:
                raise RuntimeError(f'only {n} reads')
            return fa, n
        except Exception as e:
            print(f'RETRY {run} attempt {attempt + 1}: {e!r}', flush=True)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f'{run}: download failed four times')

def job(row):
    sp, grp, lab, run, url = row[:5]
    out = f'{OUT}/{run}.tsv'
    if os.path.exists(out) and os.path.exists(f'{OUT}/{run}.n'):
        return
    try:
        t = time.time()
        fa, n = fetch(run, url)
        t1 = time.time()
        with lock:
            subprocess.run(['nice', '-n', '19', DM, 'blastx', '-q', fa, '-d', f'{W}/db/bait', '-o', out + '.tmp', '-k', '1', '-e', '1e-5',
                            '--threads', str(TH), '-b', '0.5', '--quiet', '--outfmt', '6', 'qseqid', 'sseqid', 'pident', 'length', 'evalue',
                            'bitscore', 'sstart', 'send'], check=True, timeout=1500)
        os.rename(out + '.tmp', out)
        open(f'{OUT}/{run}.n', 'w').write(f'{n}\n')
        os.remove(fa)
        print(f'{time.strftime("%T")} {sp} {grp} {run} reads={n} hits={sum(1 for _ in open(out))} '
              f'download={t1 - t:.0f}s search={time.time() - t1:.0f}s', flush=True)
    except Exception as e:
        failed.append(run)
        print(f'FAILED {sp} {grp} {run}: {e!r}', flush=True)

with cf.ThreadPoolExecutor(DL) as ex:
    list(ex.map(job, rows))
os.rmdir(SCRATCH) if not os.listdir(SCRATCH) else print('scratch kept:', SCRATCH)
print(f'ALLDONE {len(rows) - len(failed)} of {len(rows)}; failed: {failed}', flush=True)
sys.exit(1 if failed else 0)
