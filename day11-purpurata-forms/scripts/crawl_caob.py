"""CAOB podium gallery crawl (user-approved 2026-12-11). Single connection, >= 3 s between requests, generic UA.
Resumable: raw index JSON and gallery HTML cached under data/caob/html/, images skipped if present. Stops on
429/503/captcha or 3 consecutive errors. Phases: index -> galleries -> captions.tsv -> purpurata/intermedia JPGs.
CAOB photos are all rights reserved: analysis only, never redistribute.
Usage: nohup python3 -u scripts/crawl_caob.py > logs/crawl_caob.log 2>&1 &"""

import csv
import html
import json
import os
import re
import sys
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = f"{ROOT}/data/caob/html"
IMG = "/mnt/c/advent-bulk/purpurata/caob"
BASE = "https://www.caob.com.br"
UA = "Mozilla/5.0 (compatible; orchid-research-crawler/1.0)"
GAP = 3.2
os.makedirs(CACHE, exist_ok=True)
os.makedirs(IMG, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = UA
last = [0.0]
stats = dict(requests=0, cached=0, errors=0, http404=0, t0=time.time())
consec = [0]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def get(url, binary=False, headers=None):
    """One paced GET. Returns content, or None on 404. Exits on throttling/captcha/repeated errors."""
    for attempt in (1, 2):
        wait = GAP - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        stats["requests"] += 1
        try:
            r = S.get(url, timeout=60, headers=headers)
        except requests.RequestException as e:
            stats["errors"] += 1
            consec[0] += 1
            log("ERR", url, repr(e)[:200])
            if consec[0] >= 3:
                sys.exit(f"STOP: 3 consecutive errors, last {url}")
            time.sleep(30)
            continue
        if r.status_code in (429, 503):
            sys.exit(
                f"STOP: HTTP {r.status_code} (throttling) at {url}; Retry-After={r.headers.get('Retry-After')}"
            )
        if r.status_code == 404:
            stats["http404"] += 1
            log("404", url)
            return None
        if r.status_code != 200:
            stats["errors"] += 1
            consec[0] += 1
            log("HTTP", r.status_code, url)
            if consec[0] >= 3:
                sys.exit(f"STOP: 3 consecutive errors, last HTTP {r.status_code} {url}")
            time.sleep(30)
            continue
        if not binary and re.search(
            r"captcha|cf-challenge|Just a moment", r.text[:5000], re.IGNORECASE
        ):
            sys.exit(f"STOP: captcha/challenge page at {url}")
        consec[0] = 0
        return r.content if binary else r.text
    return None


def cached(name, url, headers=None):
    p = f"{CACHE}/{name}"
    if os.path.exists(p) and os.path.getsize(p) > 0:
        stats["cached"] += 1
        return open(p, encoding="utf-8").read()
    txt = get(url, headers=headers)
    if txt is None:
        return None
    if not txt.strip():
        sys.exit(f"STOP: empty body at {url}")
    open(p + ".tmp", "w", encoding="utf-8").write(txt)
    os.replace(p + ".tmp", p)
    return txt


XHR = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/plain, */*"}
# ---- phase 1: exhibition index
shows = []
for y in range(2009, 2020):
    for x in json.loads(
        cached(f"index_antiga_{y}.json", f"{BASE}/galeria/antiga?ano={y}", XHR)
    ):
        shows.append(
            dict(
                kind="antiga",
                id=x["codigo"],
                ano=y,
                titulo=x["descricao"],
                local=x["localexposicao"],
                date=str(y),
                podium_pdf="",
            )
        )
for y in range(2020, 2027):
    for x in json.loads(
        cached(f"index_api_{y}.json", f"{BASE}/api/exposicao?ano={y}&status=encerradas", XHR)
    ):
        d = (
            f"{x['ano']}-{x['mes']:02d}-{x['dia']:02d}"
            if x.get("mes") and x.get("dia")
            else str(y)
        )
        shows.append(
            dict(
                kind="nova",
                id=x["id"],
                ano=y,
                titulo=x["titulo"],
                local=f"{x['cidade']} - {x['estado']}",
                date=d,
                podium_pdf=x.get("podium") or "",
            )
        )
log(f"index: {len(shows)} exhibitions")

# ---- phase 2: gallery pages
BOX = re.compile(
    r'<div class="box box-body galeria-box[^"]*">(.*?)</div>\s*</div>', re.DOTALL
)
P = re.compile(r"<p>(.*?)</p>", re.DOTALL)
rows = []
for i, sh in enumerate(shows):
    if re.search(r"cancelad", sh["titulo"], re.IGNORECASE):
        sh["status"] = "cancelled"
        continue
    path = (
        "galeria/antiga/visualizar" if sh["kind"] == "antiga" else "galeria/visualizar"
    )
    txt = cached(
        f"gal_{sh['kind']}_{sh['id']}.html",
        f"{BASE}/{path}?ano={sh['ano']}&exposicao={sh['id']}",
    )
    if txt is None:
        sh["status"] = "404"
        continue
    h1 = re.search(r'<h1 class="h1">(.*?)</h1>', txt, re.DOTALL)
    sub = re.search(r'<div class="barra-titulo">.*?<span>(.*?)</span>', txt, re.DOTALL)
    pdf = re.search(r'href="([^"]+\.pdf)"[^>]*>\s*<i[^>]*></i>\s*Podium', txt)
    sh["podium_pdf"] = pdf.group(1) if pdf else sh["podium_pdf"]
    sh["subtitle"] = (
        re.sub(r"<br\s*/?>", " | ", html.unescape(sub.group(1))).strip() if sub else ""
    )
    boxes = BOX.findall(txt)
    sh["status"], sh["n_photos"] = "ok", len(boxes)
    for k, b in enumerate(boxes):
        ps = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in P.findall(b)]
        a = re.search(r'<a href="([^"]+)"', b)
        im = re.search(r'<img src="([^"]+)"[^>]*alt="([^"]*)"', b)
        # p order: category/placing, photo, taxon, exhibitor, city
        txtps = [p for p in ps if p]
        rows.append(
            dict(
                show_kind=sh["kind"],
                show_id=sh["id"],
                show=html.unescape(h1.group(1)).strip() if h1 else sh["titulo"],
                show_date=sh["date"],
                show_place=sh["local"],
                idx=k,
                category_placing=txtps[0] if txtps else "",
                taxon=txtps[1] if len(txtps) > 1 else "",
                exhibitor=txtps[2] if len(txtps) > 2 else "",
                city=txtps[3] if len(txtps) > 3 else "",
                n_fields=len(txtps),
                alt=html.unescape(im.group(2)).strip() if im else "",
                photo_url=a.group(1) if a else (im.group(1) if im else ""),
                thumb_url=im.group(1) if im else "",
            )
        )
    if i % 25 == 0:
        el = time.time() - stats["t0"]
        log(
            f"gallery {i + 1}/{len(shows)} rows={len(rows)} req={stats['requests']} cached={stats['cached']} "
            f"err={stats['errors']} elapsed={el / 60:.1f} min"
        )

os.makedirs(f"{ROOT}/data/caob", exist_ok=True)
F = [
    "show_kind",
    "show_id",
    "show",
    "show_date",
    "show_place",
    "idx",
    "category_placing",
    "taxon",
    "exhibitor",
    "city",
    "n_fields",
    "alt",
    "photo_url",
    "thumb_url",
]
with open(f"{ROOT}/data/caob/captions.tsv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=F, delimiter="\t")
    w.writeheader()
    w.writerows(rows)
with open(f"{ROOT}/data/caob/shows.tsv", "w", newline="") as f:
    SF = [
        "kind",
        "id",
        "ano",
        "date",
        "titulo",
        "local",
        "status",
        "n_photos",
        "subtitle",
        "podium_pdf",
    ]
    w = csv.DictWriter(
        f, fieldnames=SF, delimiter="\t", extrasaction="ignore", restval=""
    )
    w.writeheader()
    w.writerows(shows)
log(
    f"captions: {len(rows)} photos from {sum(s.get('status') == 'ok' for s in shows)} galleries; "
    f"status counts {dict((k, sum(s.get('status') == k for s in shows)) for k in ('ok', 'cancelled', '404'))}"
)

# ---- phase 3: download purpurata / intermedia photos (taxon or alt text; generous: labeling filters later)
TAX = re.compile(
    r"p[uo]rp[uo]r+[a-z]*t+a|purpurada|interm[eé]d[iy]a|intermedea|intemedia|intermdia",
    re.IGNORECASE,
)
sel = [r for r in rows if TAX.search(r["taxon"] + " " + r["alt"]) and r["photo_url"]]
log(f"download: {len(sel)} purpurata/intermedia candidate photos")
got = 0
for r in sel:
    ext = os.path.splitext(r["photo_url"].split("?")[0])[1].lower() or ".jpg"
    fn = f"{IMG}/{r['show_kind']}{r['show_id']}_{r['idx']:02d}{ext}"
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        continue
    b = get(r["photo_url"].replace(" ", "%20"), binary=True)
    if b is None:
        continue
    open(fn + ".tmp", "wb").write(b)
    os.replace(fn + ".tmp", fn)
    got += 1
    if got % 25 == 0:
        log(f"downloaded {got}/{len(sel)}")
el = time.time() - stats["t0"]
log(
    f"DONE downloaded={got} requests={stats['requests']} cached={stats['cached']} errors={stats['errors']} "
    f"404={stats['http404']} elapsed={el / 60:.1f} min"
)
json.dump(
    dict(
        stats,
        elapsed_min=el / 60,
        n_shows=len(shows),
        n_captions=len(rows),
        n_selected=len(sel),
    ),
    open(f"{ROOT}/data/caob/crawl_stats.json", "w"),
)
