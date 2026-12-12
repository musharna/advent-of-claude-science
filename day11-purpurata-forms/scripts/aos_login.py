# Log in to AOS (secure.aos.org) with ~/.config/aos/env, save session to ~/.config/aos/state.json, report landing page.
import os, sys, signal, re
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(180)
from playwright.sync_api import sync_playwright
env = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/aos/env")) if "=" in l)
OUT = os.path.expanduser("~/advent-work/purpurata-forms/data/aos")
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    c = b.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
    pg = c.new_page()
    pg.goto("https://op.aos.org/", wait_until="networkidle")
    print("start:", pg.url)
    inputs = pg.eval_on_selector_all("input", "els=>els.map(e=>[e.id,e.name,e.type])")
    print("inputs:", inputs)
    pw = pg.locator("#password")
    user = pg.locator("#email")
    user.fill(env["AOS_USER"]); pw.fill(env["AOS_PASS"])
    pg.click("#btnLogin")
    pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(4000)
    print("after:", pg.url, "|", pg.title())
    if "secure.aos.org/login" in pg.url:
        pg.screenshot(path=f"{OUT}/login_fail.png"); sys.exit("LOGIN FAILED: still on login page")
    if "op.aos.org" not in pg.url:
        pg.goto("https://op.aos.org/", wait_until="networkidle"); pg.wait_for_timeout(3000)
        print("op:", pg.url, "|", pg.title())
    pg.screenshot(path=f"{OUT}/landing.png", full_page=True)
    open(f"{OUT}/landing.html", "w").write(pg.content())
    c.storage_state(path=os.path.expanduser("~/.config/aos/state.json")); os.chmod(os.path.expanduser("~/.config/aos/state.json"), 0o600)
    txt = re.sub(r"\s+", " ", pg.inner_text("body"))[:1500]
    print("text:", txt.replace(env["AOS_USER"], "<user>"))
    b.close()
