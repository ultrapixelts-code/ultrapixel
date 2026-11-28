#!/usr/bin/env python3
"""IndexNow for studio.ultrapixel.it, after Render deploys a push to grafico-ai.

  indexnow_studio.py OLD_DIR NEW_DIR

OLD_DIR / NEW_DIR are checkouts of the commit before and after the push (OLD_DIR may be missing).
The studio's sitemap and pages are generated from each checkout (grafico/server/pagina.py, the same code Render runs).
An address is sent if it is new in the sitemap, its sitemap entry changed, or its page changed.
Before sending, the script waits until studio.ultrapixel.it serves the new pages (Render deploy finished), up to WAIT seconds;
if that does not happen it sends anyway. Never fails: problems are logged and it exits 0.
"""
import json, os, subprocess, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import indexnow as n

SITE = "https://studio.ultrapixel.it"
WAIT = int(os.environ.get("STUDIO_WAIT", "1500"))

RENDER = r"""
import json, sys
sys.path.insert(0, ".")
import pagina
print(json.dumps({"sitemap": pagina.sitemap(), "pages": {lg: pagina.rendi(lg) for lg in pagina.LINGUE}}))
"""


def render(root):
    server = os.path.join(root, "grafico", "server")
    if not os.path.isfile(os.path.join(server, "pagina.py")):
        return None
    out = subprocess.run([sys.executable, "-I", "-c", RENDER], cwd=server, capture_output=True, text=True, timeout=120)
    if out.returncode:
        n.log(f"pages of {root} could not be generated: {out.stderr[-300:]}")
        return None
    d = json.loads(out.stdout)
    # address -> page html, using the sitemap's own addresses (…/it/ -> page "it")
    pages = {u: d["pages"].get(u[len(SITE):].strip("/")) for u in n.entries(d["sitemap"], SITE)}
    return n.entries(d["sitemap"], SITE), pages


def live(url):
    try:
        return n.get(url).decode("utf-8", "replace")
    except Exception:
        return None


def main(old_dir, new_dir):
    os.chdir(new_dir)
    key = json.load(open("content/en.json", encoding="utf-8"))["site"].get("indexNowKey", "")
    if not os.path.isfile(f"grafico/{key}.txt") or open(f"grafico/{key}.txt").read().strip() != key:
        n.log(f"grafico/{key}.txt missing or with different content: skipped"); return
    new = render(new_dir)
    if not new:
        n.log("new pages not generated: skipped"); return
    old = render(old_dir) if old_dir and os.path.isdir(old_dir) else None
    entries, pages = new
    if old is None:
        urls = list(entries)
        n.log("no previous version: all addresses count as new")
    else:
        o_entries, o_pages = old
        added = [u for u in entries if u not in o_entries]
        edited = [u for u in entries if u in o_entries and (entries[u] != o_entries[u] or pages[u] != o_pages.get(u))]
        n.log(f"{len(added)} added, {len(edited)} changed, {len(entries) - len(added) - len(edited)} unchanged")
        urls = added + edited
    if not urls:
        n.log(f"{SITE}: nothing added or changed, no request"); return
    t0 = time.time()
    while True:
        pending = [u for u in urls if pages[u] is not None and live(u) != pages[u]]
        if not pending:
            n.log(f"new pages live after {int(time.time() - t0)} s"); break
        if time.time() - t0 > WAIT:
            n.log(f"after {WAIT} s {len(pending)} page(s) still not the new version on {SITE}: sending anyway"); break
        time.sleep(30)
    if live(f"{SITE}/{key}.txt") is None:
        n.log(f"{SITE}/{key}.txt not reachable: the request may be refused")
    n.send(SITE, urls, key)


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else ".")
    except Exception as e:
        n.log(f"error {e!r}")
    sys.exit(0)
