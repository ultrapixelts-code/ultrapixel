#!/usr/bin/env python3
"""IndexNow for ultrapixel.it / ultrapixel.fr.

The key comes from content/en.json (site.indexNowKey); the public key file <key>.txt sits at the site root.

  snapshot SITE_URL DIR   before the upload: saves the live sitemap and a hash of each live page listed in it
  send SITE_URL DIR       after the upload: sends the pages of the new sitemap that were added or changed
  send SITE_URL --all     sends every page of the sitemap (one-off)

A page is sent if its address is new in the sitemap, its sitemap entry changed (e.g. lastmod, language links),
or the built page differs from the one that was live before the upload. Only addresses of SITE_URL's own host
go into its request; up to 10,000 per request. This script never fails: every problem is logged and it exits 0.
"""
import hashlib, json, os, re, sys, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000
UA = {"User-Agent": "UltraPixel-publish/1.0"}


def log(msg):
    print(f"IndexNow: {msg}", flush=True)


def get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def entries(xml, site):
    """{address: whole <url> entry} for the addresses of this site only."""
    out = {}
    for block in re.findall(r"<url>.*?</url>", xml, re.S):
        m = re.search(r"<loc>([^<]+)</loc>", block)
        if m and m.group(1).startswith(site + "/"):
            out[m.group(1)] = block.strip()
    return out


def local_file(url, site):
    path = url[len(site):].split("#")[0].split("?")[0].lstrip("/")
    return path + "index.html" if path == "" or path.endswith("/") else path


def sha(b):
    return hashlib.sha256(b).hexdigest()


def snapshot(site, out):
    os.makedirs(out, exist_ok=True)
    try:
        xml = get(f"{site}/sitemap.xml").decode("utf-8", "replace")
    except Exception as e:
        log(f"previous sitemap not readable ({e}): every address of the new sitemap will count as new")
        return
    urls = list(entries(xml, site))
    if not urls:   # e.g. a hosting firewall answering with its own page
        log(f"the live sitemap of {site} lists none of its addresses, received: {xml[:300]!r}; every address will count as new")
        return
    open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8").write(xml)

    def h(u):
        try:
            return u, sha(get(u))
        except Exception:
            return u, None
    with ThreadPoolExecutor(4) as ex:
        hashes = dict(ex.map(h, urls))
    json.dump(hashes, open(os.path.join(out, "pages.json"), "w"))
    log(f"snapshot of {site}: {len(urls)} addresses, {sum(v is not None for v in hashes.values())} pages read")


def changed(site, new, prev_dir):
    try:
        old = entries(open(os.path.join(prev_dir, "sitemap.xml"), encoding="utf-8").read(), site)
    except Exception:
        log("no previous sitemap: all addresses count as new")
        return list(new)
    try:
        hashes = json.load(open(os.path.join(prev_dir, "pages.json")))
    except Exception:
        hashes = {}
    added, edited = [], []
    for u, block in new.items():
        if u not in old:
            added.append(u); continue
        f = local_file(u, site)
        page_new = sha(open(f, "rb").read()) if os.path.isfile(f) else None
        if block != old[u] or page_new is None or hashes.get(u) is None or page_new != hashes[u]:
            edited.append(u)
    log(f"{len(added)} added, {len(edited)} changed, {len(new) - len(added) - len(edited)} unchanged")
    return added + edited


def send(site, urls, key):
    host = site.split("//", 1)[1]
    first = None
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        body = json.dumps({"host": host, "key": key, "keyLocation": f"{site}/{key}.txt", "urlList": part}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8", **UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                status, text = r.status, r.read()[:500]
        except urllib.error.HTTPError as e:
            status, text = e.code, e.read()[:500]
        except Exception as e:
            status, text = None, repr(e).encode()
        first = status if first is None else first
        ok = status in (200, 202)
        log(f"{host} request {i // BATCH + 1}: {len(part)} addresses, HTTP {status}" + ("" if ok else f", response {text!r}"))
    return first


def main(argv):
    if len(argv) < 3 or argv[0] not in ("snapshot", "send"):
        log(__doc__); return
    mode, site = argv[0], argv[1].rstrip("/")
    if mode == "snapshot":
        snapshot(site, argv[2]); return
    try:
        key = json.load(open("content/en.json", encoding="utf-8"))["site"]["indexNowKey"]
    except Exception as e:
        log(f"key not found in content/en.json site.indexNowKey ({e}): skipped"); return
    if not re.fullmatch(r"[0-9a-f]{32}", key or ""):
        log("site.indexNowKey is not 32 hexadecimal characters: skipped"); return
    if not os.path.isfile(f"{key}.txt") or open(f"{key}.txt").read().strip() != key:
        log(f"{key}.txt missing at the site root or with different content: skipped"); return
    new = entries(open("sitemap.xml", encoding="utf-8").read(), site)
    urls = list(new) if argv[2] == "--all" else changed(site, new, argv[2])
    if not urls:
        log(f"{site}: nothing added or changed, no request"); return
    send(site, urls, key)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:   # a failed IndexNow call must never stop a publish
        log(f"error {e!r}, publish continues")
    sys.exit(0)
