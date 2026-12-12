# requests.Session carrying the saved OrchidPro login (~/.config/aos/state.json); fails loud if the session expired.
import json, os, requests
def session():
    st = json.load(open(os.path.expanduser("~/.config/aos/state.json")))
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    s.headers["X-Requested-With"] = "XMLHttpRequest"
    for ck in st["cookies"]:
        s.cookies.set(ck["name"], ck["value"], domain=ck["domain"], path=ck["path"])
    return s
def basic_search(s, keyword, page=1, size=100, exact="Exact", stype="species"):
    r = s.post("https://op.aos.org/Award/BasicSearch", data={"keyword": keyword, "IsExactSearch": exact, "searchType": stype,
               "page": page, "pageSize": size, "sort": "", "group": "", "filter": ""}, timeout=60, allow_redirects=False)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("application/json"):
        raise RuntimeError(f"BasicSearch {keyword!r} p{page}: HTTP {r.status_code} {r.headers.get('content-type')} {r.text[:300]!r}")
    return r.json()
