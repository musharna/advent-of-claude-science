"""Second measurement: first N reads of the READ 2 file, same bait set and diamond settings as ../scripts/11_count.py.
In: r2/lotus_white.tsv (species group label run url nreads). Out: r2/hits_lotus/<run>.tsv, .n. Run: python3 -I scripts/r2_count.py"""
import concurrent.futures as cf, os, subprocess, sys, threading, time, zlib
A = './audit'
DM = './db/diamond'; DB = './main/db/bait'
lock = threading.Lock()
def reads(path, n):
    """first n sequences from a possibly truncated gzip file (multi-member safe)"""
    d, buf, lines = zlib.decompressobj(31), b'', []
    with open(path, 'rb') as f:
        while len(lines) < 4 * n:
            c = f.read(1 << 20)
            if not c: break
            while c:
                try: out = d.decompress(c)
                except zlib.error: return lines[1::4][:n]
                buf += out
                c = d.unused_data if d.eof else b''
                if d.eof: d = zlib.decompressobj(31)
            parts = buf.split(b'\n'); buf = parts.pop(); lines += parts
    return lines[1::4][:len(lines) // 4][:n]
def save(run, hits, s):
    with open(f'{A}/r2/genereads/{run}.fa', 'w') as o:
        for l in open(hits):
            q, sub, pid = l.split('\t')[:3]
            if sub.split('|')[0] in ('DFR', 'ANS'): o.write(f'>{q}|{sub}|{pid}\n{s[int(q)].decode()}\n')
def job(row):
    sp, grp, lab, run, url, n = row; n = int(n)
    out, fq = f'{A}/r2/hits_lotus/{run}.tsv', f'{A}/r2/fq/{run}_2.part.gz'
    if os.path.exists(out): return
    want, t = int(n * 95), time.time()
    for attempt in range(12):
        have = os.path.getsize(fq) if os.path.exists(fq) else 0
        if have < want:
            # resume by explicit range (same effect as -C -, but with an end point)
            subprocess.run(['timeout', '400', 'curl', '-s', '-f', '-A', 'research-script', '-r', f'{have}-{want}', 'https://' + url, '-o', fq + '.x'])
            if os.path.exists(fq + '.x'):
                with open(fq, 'ab') as o, open(fq + '.x', 'rb') as i: o.write(i.read())
                os.remove(fq + '.x')
            have = os.path.getsize(fq) if os.path.exists(fq) else 0
            if have < want: time.sleep(5); continue
        s = reads(fq, n)
        if len(s) >= n: break
        want = int(want * 1.3)
    else:
        print('FAILED', run, flush=True); return
    with lock:
        fa = f'{A}/r2/fq/{run}.fa'
        with open(fa, 'wb') as o:
            for i, x in enumerate(s): o.write(b'>%d\n%s\n' % (i, x))
        subprocess.run(['timeout', '1500', 'nice', '-n', '19', DM, 'blastx', '-q', fa, '-d', DB, '-o', out + '.tmp', '-k', '1', '-e', '1e-5', '--threads', '2',
                        '-b', '0.5', '--quiet', '--outfmt', '6', 'qseqid', 'sseqid', 'pident', 'length', 'evalue', 'bitscore', 'sstart', 'send'], check=True)
        save(run, out + '.tmp', s); os.rename(out + '.tmp', out); os.remove(fa); os.remove(fq)
    open(f'{A}/r2/hits_lotus/{run}.n', 'w').write(f'{len(s)}\n')
    print(time.strftime('%T'), sp, grp, run, len(s), 'reads', len(s[0]), 'nt', f'{time.time()-t:.0f}s', flush=True)
rows = [l.rstrip('\n').split('\t') for l in open(f'{A}/r2/lotus_white.tsv')]
with cf.ThreadPoolExecutor(2) as ex: list(ex.map(job, rows))
print('ALLDONE', flush=True)
