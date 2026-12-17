#!/usr/bin/env python3
"""Builds the UltraPixel static site.

  python3 build.py

All copy lives in content/<lang>.json. English is written to the site root;
any other language listed in LANGS is written under /<lang>/.
To change a work tile, a case study or a social tile, edit content/en.json
(image file name in /assets, title, finishes) and run this script again.
The scroll sequence on the homepage lives in src/film.* and is not generated.
"""
import hashlib, html, json, os, random, re, shutil, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
LANGS = ["it", "en", "fr", "de"]   # every language except English is content/i18n/<lang>.json: a map from the English string to its translation
LANG_NAMES = {"en": "English", "it": "Italiano", "fr": "Français", "de": "Deutsch"}
DEFAULT = "en"   # language the content is written in
XDEF = "it"      # language used as hreflang x-default (launch builds: English, the version for the rest of the world)
HOME = "it"      # language served at the site root; the others live under /<lang>/
e = html.escape


def rd(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


_VER = {}


def _ver(m):
    """Stylesheets and scripts carry a short fingerprint of their content, so a browser never keeps an old copy after an update."""
    name = m.group(1)
    if name not in _VER:
        src = os.path.join(ROOT, "src", name) if name.startswith("film.") else os.path.join(ROOT, "assets", name)
        _VER[name] = hashlib.md5(open(src, "rb").read()).hexdigest()[:8] if os.path.exists(src) else ""
    return f'/assets/{name}{"?v=" + _VER[name] if _VER[name] else ""}"'


SKIP = ()   # launch builds: folders of the languages published on the other domain (not written)


def wr(p, s):
    if SKIP and p.startswith(SKIP):
        return
    first = p.split("/")[0]   # the file goes to the address in its own language
    l = first if first in LANGS and first != HOME else HOME
    p = (p[:len(first) + 1] if l != HOME else "") + lrel(l, "/" + (p[len(first) + 1:] if l != HOME else p))[1:]
    if p.endswith(".html"):
        s = _localize_links(s)
        an = SLUGS.get(l, {}).get("anchors", {}) if isinstance(SLUGS.get(l), dict) else {}
        if an:   # section names in the language of the page: id="sectors" -> id="settori", href="#sectors" -> href="#settori"
            s = re.sub(r'(id|href)="(#?)([a-z-]+)"', lambda m: f'{m.group(1)}="{m.group(2)}{an.get(m.group(3), m.group(3))}"' if (m.group(1) == "id") != bool(m.group(2)) else m.group(0), s)
        s = re.sub(r'/assets/([\w.-]+\.(?:css|js))"', _ver, s)
    p = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


# ---------------------------------------------------------------- visuals
def pattern(x, y, size, n, seed, finder=False):
    """A code-like module grid (decorative, not scannable)."""
    r = random.Random(seed); c = size / n; out = []
    for i in range(n):
        for j in range(n):
            edge = i == 0 or j == n - 1
            if edge or r.random() < .48:
                out.append(f'<rect x="{x+i*c:.2f}" y="{y+j*c:.2f}" width="{c:.2f}" height="{c:.2f}"/>')
    if finder:
        for fx, fy in ((0, 0), (n - 5, 0), (0, n - 5)):
            out.append(f'<rect x="{x+fx*c:.2f}" y="{y+fy*c:.2f}" width="{5*c:.2f}" height="{5*c:.2f}" fill="#fff"/>'
                       f'<rect x="{x+fx*c:.2f}" y="{y+fy*c:.2f}" width="{5*c:.2f}" height="{5*c:.2f}" fill="none" stroke="#111" stroke-width="{c:.2f}"/>'
                       f'<rect x="{x+(fx+1.5)*c:.2f}" y="{y+(fy+1.5)*c:.2f}" width="{2*c:.2f}" height="{2*c:.2f}"/>')
    return '<g fill="#111">' + "".join(out) + "</g>"


SERIF = "font-family=\"Bodoni Moda,Didot,serif\""
MONO = "font-family=\"IBM Plex Mono,monospace\""
SANS = "font-family=\"Hanken Grotesk,Arial,sans-serif\""
LABELS = {
    "food": ("left:18.3%;top:41.3%;width:63.4%;height:39.1%", f'''<svg viewBox="0 0 190 180" preserveAspectRatio="none" aria-hidden="true"><rect width="190" height="180" fill="#F6F1E7"/><rect width="190" height="32" fill="#9E1B1B"/>
<text x="95" y="20" text-anchor="middle" {MONO} font-size="7.5" letter-spacing="3" fill="#F6F1E7">TRADITIONAL RECIPE</text>
<text x="95" y="82" text-anchor="middle" {SERIF} font-style="italic" font-size="31" fill="#1b1b1b">Rosso Vivo</text>
<path d="M50 94H140" stroke="#9E1B1B" stroke-width=".8"/><text x="95" y="110" text-anchor="middle" {MONO} font-size="8" letter-spacing="2.5" fill="#1b1b1b">TOMATO PASSATA</text>
<circle cx="95" cy="138" r="13" fill="#9E1B1B"/><path d="M95 124c-3-5 4-7 6-3" stroke="#2f5d2a" stroke-width="2" fill="none"/>
<text x="95" y="170" text-anchor="middle" {MONO} font-size="7" fill="#555">500 g</text></svg>'''),
    "cosmetic": ("left:32%;top:52.2%;width:36%;height:32.6%", f'''<svg viewBox="0 0 108 150" preserveAspectRatio="none" aria-hidden="true"><rect x="5" y="5" width="98" height="140" fill="none" stroke="#fff" stroke-width=".8" opacity=".85"/>
<text x="54" y="62" text-anchor="middle" {SERIF} font-size="34" fill="#fff">N°4</text><text x="54" y="84" text-anchor="middle" {MONO} font-size="7" letter-spacing="3" fill="#fff">FACE OIL</text>
<path d="M34 98H74" stroke="#fff" stroke-width=".7"/><text x="54" y="130" text-anchor="middle" {MONO} font-size="6" fill="#fff">30 ml · 1 fl oz</text></svg>'''),
    "pharma": ("left:23.3%;top:41.3%;width:53.4%;height:43.5%", f'''<svg viewBox="0 0 160 200" preserveAspectRatio="none" aria-hidden="true"><rect width="160" height="200" fill="#fff"/><rect width="160" height="30" fill="#1F4E8C"/>
<text x="12" y="19" {MONO} font-size="7.5" letter-spacing="2" fill="#fff">FOOD SUPPLEMENT</text><text x="12" y="74" {SANS} font-weight="600" font-size="25" fill="#14233a">Vitamin D3</text>
<text x="12" y="92" {SANS} font-size="11" fill="#14233a">60 capsules</text><path d="M12 106H148" stroke="#1F4E8C" stroke-width="1"/>
<g {MONO} font-size="7" fill="#14233a"><text x="12" y="150">LOT 000000</text><text x="12" y="162">EXP 00/0000</text><text x="12" y="186" font-size="5.5" fill="#667">Variable data per label</text></g>{pattern(104, 136, 44, 12, 7)}</svg>'''),
    "industrial": ("left:16.7%;top:40.4%;width:66.6%;height:23.1%", f'''<svg viewBox="0 0 200 106" preserveAspectRatio="none" aria-hidden="true"><rect width="200" height="106" fill="#fff"/><rect width="14" height="106" fill="#E2671B"/>
<text x="24" y="34" {SANS} font-weight="700" font-size="17" fill="#111">HYDRAULIC OIL</text><text x="24" y="52" {SANS} font-size="12" fill="#111">ISO VG 46 · 200 L</text>
<g {MONO} font-size="7" fill="#111"><text x="24" y="80">BATCH 000000</text><text x="24" y="92">SN 0000-0000</text></g>{pattern(138, 44, 52, 21, 11, True)}</svg>'''),
}


# Scroll-film label per language. g = bottle w,h / label centre x,y in the bottle / flat label w,h / end squeeze x,y
# (when the bottle is a photo that already wears the label, the flat label is squeezed onto it and faded out).
FILM = {"": {"a": "/assets", "vb": "0 0 1500 1000", "die": "src/die.txt", "g": [333, 1026, 167.8, 767.8, 450, 300, 0.79, 1.208], "sw": 900, "sz": "(max-width:899px) 70vw, 800px", "qc": [(30, 31), (61, 52), (27, 70)]}}
FORM_ENDPOINT = ""   # --form-endpoint=… : overrides site.formEndpoint (Render preview: /api/preview-lead, so tests never reach the real lead inbox)
QUOTE_API = ""   # --quote-api=https://… : where the price page sends its requests when the site is served as plain files
PUB = {}   # launch builds: language -> public base URL of that language (set in build())


def _host(u):
    return urllib.parse.urlparse(u).netloc


def elsewhere(l):
    """Launch builds: True when language l is published on another domain (French on ultrapixel.fr, the others on ultrapixel.it).
    Those pages are not written in this build: each page has one public address, on its own domain."""
    return l in PUB and HOME in PUB and _host(PUB[l]) != _host(PUB[HOME])


def studio_link(C, placement=""):
    """Studio in the page language (studio.ultrapixel.it/<lang>/); UTM: source = this domain, campaign = where the link is."""
    s = C["site"]; base = s.get("studioUrl", "").rstrip("/")
    if not base:
        return ""
    q = f'?utm_source={"ultrapixel.fr" if HOME == "fr" else "ultrapixel.it"}&utm_medium=site&utm_campaign={placement}' if placement else ""
    return f'{base}/{C["lang"]}/{q}'


SLUGS = json.load(open(os.path.join(ROOT, "content/slugs.json"), encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "content/slugs.json")) else {}


def lrel(l, rel):
    """Address of a page in language l: the English address with its words in that language (content/slugs.json),
    e.g. it: /wine-spirits/ -> /etichette-vino-distillati/, /blog/ppwr-and-labels/ -> /blog/ppwr-etichette/. Query and #anchor kept."""
    m = SLUGS.get(l)
    if not m or not rel.startswith("/"):
        return rel
    cut = min([i for i in (rel.find("?"), rel.find("#")) if i >= 0] or [len(rel)])
    parts = rel[:cut].split("/")
    if len(parts) > 2 and parts[1] == "blog" and parts[2] in m.get("blog", {}):
        parts[2] = m["blog"][parts[2]]
    elif len(parts) > 1 and parts[1] in m.get("pages", {}):
        parts[1] = m["pages"][parts[1]]
    tail = rel[cut:]
    if "#" in tail:   # section of the page (#sectors -> #settori)
        q, f = tail.split("#", 1)
        tail = q + "#" + m.get("anchors", {}).get(f, f)
    return "/".join(parts) + tail


def _localize_links(s):
    """Every address in a page (relative links, and absolute links to the sites) with the words of its own language."""
    others = [l for l in LANGS if l != HOME]
    def rel_lang(path, root):
        for l in others if root == HOME else [x for x in LANGS if x != root]:
            if path == f"/{l}" or path.startswith(f"/{l}/"):
                return l, path[len(l) + 1:] or "/"
        return root, path
    def one(path, root, prefix=""):
        l, rest = rel_lang(path, root)
        return prefix + ("" if l == root else "/" + l) + lrel(l, rest)
    s = re.sub(r'(=")(/(?!/)[^"]*)"', lambda m: m.group(1) + one(m.group(2), HOME) + '"', s)
    hosts = {"ultrapixel.fr": "fr", "ultrapixel.it": "it"}
    if PUB:
        hosts = {_host(u): l for l, u in PUB.items() if urllib.parse.urlparse(u).path in ("", "/")}
    return re.sub(r'https://(' + "|".join(re.escape(h) for h in hosts) + r')(/[^"\'\s<>)\\]*)',
                  lambda m: one(m.group(2), hosts[m.group(1)], "https://" + m.group(1)), s)


def pub(C, l, rel):
    """Public URL of a page in language l. Before launch every language lives on this site; at launch a language
    with its own country domain (site.countryDomains) lives at that domain's root and the rest on the main domain."""
    if l in PUB:
        return PUB[l] + lrel(l, rel)
    return C["site"]["url"].rstrip("/") + ("" if l == HOME else "/" + l) + lrel(l, rel)


def offices(C):
    """Main address plus the other offices; the office of the root language's country comes first."""
    s = C["site"]; o = [(s["legalName"], s["address"])] + [(x["name"], x["address"]) for x in s.get("offices", [])]
    lead = [x for x in s.get("offices", []) if x.get("lang") == HOME]
    return [(x["name"], x["address"]) for x in lead] + [x for x in o if x[0] not in [y["name"] for y in lead]]


def office_cards(C):
    """Each site as a clear block: role and country, company name, street, postcode and town, country (one per line)."""
    s, ui = C["site"], C["ui"]
    hq = {"name": s["legalName"], "street": s["street"], "postalCode": s["postalCode"], "locality": s["locality"] + (f' ({s["region"]})' if s.get("region") else ""),
          "country": s["country"], "role": ui["hqRole"]}
    rest = [dict(x, role="") for x in s.get("offices", [])]
    lead = [x for x in rest if x.get("lang") == HOME]
    out = lead + [hq] + [x for x in rest if x not in lead]
    country = lambda c: ui.get("country" + c, c)
    return [(" · ".join(t for t in (x["role"], country(x["country"])) if t), x["name"], [x["street"], f'{x["postalCode"]} {x["locality"]}', country(x["country"])]) for x in out]


LANG_HINT = {   # banner shown on root-language pages to a browser set to another language: text, button, "stay" link
    "en": ("This site is also available in English.", "Switch to English", "Stay"),
    "fr": ("Ce site existe aussi en français.", "Passer au français", "Rester"),
    "de": ("Diese Website gibt es auch auf Deutsch.", "Auf Deutsch ansehen", "Bleiben"),
    "it": ("Questo sito è disponibile anche in italiano.", "Passa all'italiano", "Resta"),
}


def lang_hint(C):
    """Root-language pages only: a browser set to another language sees a small banner offering its own version
    (unknown languages are offered English). Nobody is redirected automatically, so crawlers always read the page they asked for.
    A language picked by hand, or the banner closed, is remembered."""
    # a country domain (site.countryDomains) always opens in its own language: no banner there
    if C["lang"] != HOME or len(LANGS) < 2 or HOME in C["site"].get("countryDomains", {}):
        return ""
    others = [l for l in LANGS if l != HOME]
    texts = {l: LANG_HINT[l] for l in others if l in LANG_HINT}
    cd = C["site"].get("countryDomains", {})   # a language with its own domain is offered there (e.g. ultrapixel.fr)
    base = {l: (PUB[l].rstrip("/") if l in PUB and l in cd else "/" + l) for l in others}
    return ("<script>(function(){try{var L=" + json.dumps(others) + ",X=" + json.dumps(texts, ensure_ascii=False) + ",s=null;try{s=localStorage.getItem('up_lang')}catch(e){}"
            "if(s)return;var b=((navigator.languages&&navigator.languages[0])||navigator.language||'').slice(0,2).toLowerCase();"
            "if(!b||b==='" + HOME + "')return;var t=L.indexOf(b)>-1?b:'" + DEFAULT + "',x=X[t];if(!x)return;"
            "var B=" + json.dumps(base) + ";var go=function(){var d=document.createElement('div');d.className='lhint';d.setAttribute('role','region');d.setAttribute('lang',t);d.setAttribute('aria-label',x[1]);"
            "var p=document.createElement('p');p.textContent=x[0];var a=document.createElement('a');a.className='cta pill';var al=document.querySelector('link[rel=alternate][hreflang='+t+']');a.href=(al?al.href:B[t]+'/')+location.search+location.hash;a.setAttribute('hreflang',t);a.textContent=x[1]+' \u2197';"
            "var c=document.createElement('button');c.type='button';c.className='cta';c.textContent=x[2];c.onclick=function(){try{localStorage.setItem('up_lang','" + HOME + "')}catch(e){}d.remove()};"
            "d.appendChild(p);d.appendChild(a);d.appendChild(c);document.body.appendChild(d)};"
            "document.readyState==='loading'?document.addEventListener('DOMContentLoaded',go):go()}catch(e){}})()</script>\n"
            "<style>.lhint{position:fixed;left:16px;right:16px;bottom:16px;z-index:90;max-width:660px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;"
            "padding:16px 18px;background:var(--white);color:var(--ink);border:1px solid var(--hair);border-radius:14px;box-shadow:0 18px 50px rgba(16,18,20,.16)}"
            ".lhint p{flex:1 1 220px;margin:0;font:400 15px/1.35 var(--body)}.lhint .cta.pill{padding:11px 18px}.lhint button.cta{background:none;border:0;cursor:pointer;color:var(--gra)}</style>\n")


def seo_extra(C, P, path, meta, langs=None):
    """hreflang alternates (once more than one language exists) and JSON-LD: Organization everywhere,
    WebSite on the homepage, BreadcrumbList on inner pages, Service on sector and landing pages."""
    s = C["site"]; base = s["url"].rstrip("/"); rel = path[len(P) - 1:]
    alts = ""
    if len(LANGS) > 1 and (langs is None or len(langs) > 1) and rel.endswith("/"):   # not on single files (404.html)
        alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{pub(C, l, rel)}">' for l in (langs or LANGS))
        alts += f'<link rel="alternate" hreflang="x-default" href="{pub(C, XDEF if langs is None or XDEF in langs else langs[0], rel)}">'
    org = {"@type": "Organization", "@id": base + "/#organization", "name": s["name"], "legalName": s["legalName"], "url": base + "/",
           "description": s["description"], "foundingDate": s["founded"], "logo": base + "/assets/logo.png",
           "address": {"@type": "PostalAddress", "streetAddress": s["street"], "postalCode": s["postalCode"], "addressLocality": s["locality"],
                       "addressRegion": s["region"], "addressCountry": s["country"]}, "vatID": s["vatID"],
           "areaServed": "Europe", "knowsAbout": ["Label design", *[t["title"] for t in C["technologies"]["items"]]]}
    if s.get("offices"):
        org["location"] = [{"@type": "Place", "name": x["name"], "address": {"@type": "PostalAddress", "streetAddress": x["street"], "postalCode": x["postalCode"],
                            "addressLocality": x["locality"], "addressCountry": x["country"]}} for x in s["offices"]]
    if s["email"]: org["email"] = s["email"]
    if s["phone"]: org["telephone"] = s["phone"]
    same = [u for u in (s["linkedin"], s["instagram"], *s.get("sameAs", [])) if u]
    if same: org["sameAs"] = same
    graph = [org]
    # LocalBusiness: the production site in Trieste and each office (local searches, maps, "etichettificio Trieste")
    def local(i, name, street, postal, city, country, region=None, extra=None):
        lb = {"@type": "LocalBusiness", "@id": base + f"/#location-{i}", "name": name, "parentOrganization": {"@id": org["@id"]}, "url": base + "/",
              "image": base + "/assets/logo.png", "address": {"@type": "PostalAddress", "streetAddress": street, "postalCode": postal, "addressLocality": city, "addressCountry": country}}
        if region: lb["address"]["addressRegion"] = region
        for k, v in (extra or {}).items():
            if v: lb[k] = v
        return lb
    hq = {"telephone": s["phone"], "email": s["email"], "sameAs": s.get("sameAsHQ") or same or None}
    if s.get("geo"): hq["geo"] = {"@type": "GeoCoordinates", "latitude": s["geo"][0], "longitude": s["geo"][1]}
    if s.get("openingHours"): hq["openingHours"] = s["openingHours"]
    graph.append(local("trieste", s["legalName"], s["street"], s["postalCode"], s["locality"], s["country"], s["region"], hq))
    for x in s.get("offices", []):
        ex = {k: x.get(k) for k in ("telephone", "email", "sameAs")}
        if x.get("geo"): ex["geo"] = {"@type": "GeoCoordinates", "latitude": x["geo"][0], "longitude": x["geo"][1]}
        if x.get("openingHours"): ex["openingHours"] = x["openingHours"]
        graph.append(local(x["locality"].lower(), x["name"], x["street"], x["postalCode"], x["locality"], x["country"], None, ex))
    if rel == "/":
        graph.append({"@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": s["name"], "inLanguage": C["lang"], "publisher": {"@id": org["@id"]}})
    else:
        name = meta["title"].split(" | ")[0]
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": C["ui"]["home"], "item": pub(C, C["lang"], "/")},
            {"@type": "ListItem", "position": 2, "name": name, "item": pub(C, C["lang"], rel)}]})
        svc = {x["slug"]: (x["title"] + " labels", x["copy"]) for x in C["sectors"]}
        svc.update({x["slug"]: (x["h1"], x["lead"]) for x in C["landings"]})
        slug = rel.strip("/")
        if slug in svc:
            graph.append({"@type": "Service", "name": svc[slug][0], "description": svc[slug][1], "serviceType": "Self-adhesive label printing and finishing",
                          "provider": {"@id": org["@id"]}, "areaServed": "Europe", "url": pub(C, C["lang"], rel)})
    return alts + '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False) + "</script>"


def wa_url(C):
    """WhatsApp chat link with a short prefilled message in the page language."""
    return "https://wa.me/" + re.sub(r"\D", "", C["site"]["whatsapp"]) + "?text=" + urllib.parse.quote(C["ui"]["whatsappMsg"])


# ---------------------------------------------------------------- MATERIAL INTELLIGENCE design system
def lhref(l, path, P, langs=None):
    """Same page in language l; the home of l when this page is not published in l (blog articles) or is a single file (404).
    Launch builds: a language that lives on the other domain gets its final absolute address, never one that redirects."""
    rest = lrel(l, "/" + (path[len(P):] if (langs is None or l in langs) and path.endswith("/") else ""))
    if elsewhere(l):
        return PUB[l] + rest
    return ("" if l == HOME else "/" + l) + rest


def tracking(C):
    """Tag Manager + cookie banner: on builds whose root language is in site.trackingHomes (it = ultrapixel.it, fr = ultrapixel.fr)."""
    s = C["site"]
    return bool(s.get("gtmId")) and HOME in s.get("trackingHomes", [])


def tag_head(C):
    """First thing in <head>: Consent Mode v2 defaults (everything denied), the visitor's stored choice, then Google Tag Manager."""
    if not tracking(C):
        return ""
    gid = C["site"]["gtmId"]
    return ("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}window.upTag=1;"
            "gtag('consent','default',{ad_storage:'denied',analytics_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',wait_for_update:500});"
            "gtag('set','ads_data_redaction',true);gtag('set','url_passthrough',true);"
            "(function(){var m=document.cookie.match(/(?:^|; )up_consent=([^;]+)/);if(!m)return;try{var c=JSON.parse(decodeURIComponent(m[1])),a=c.analytics?'granted':'denied',k=c.marketing?'granted':'denied';"
            "gtag('consent','update',{analytics_storage:a,ad_storage:k,ad_user_data:k,ad_personalization:k})}catch(e){}})();</script>\n"
            "<!-- Google Tag Manager -->\n<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],"
            "j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
            f"}})(window,document,'script','dataLayer','{gid}');</script>\n<!-- End Google Tag Manager -->\n")


def consent_ml(C, P):
    """Cookie banner (assets/tag.js shows it when no choice is stored). Accept and Reject look the same; closing it rejects."""
    if not tracking(C):
        return ""
    t = C["consent"]
    opt = lambda k, on="": (f'<label class="ckb-o"><span><b>{e(t[k])}</b><small>{e(t[k + "P"])}</small></span>'
                            f'<input type="checkbox" {on or ('id="ck-' + k[:2] + '"')}><i aria-hidden="true"></i></label>')
    return (f'<div class="ckb" id="ckb" role="dialog" aria-labelledby="ckb-t" aria-describedby="ckb-p" hidden>'
            f'<button class="ckb-x" type="button" data-ck="close" aria-label="{e(t["close"])}" title="{e(t["close"])}">×</button>'
            f'<p class="mi" id="ckb-t">{e(t["title"])}</p><p class="ckb-p" id="ckb-p">{e(t["text"])} <a href="{P}cookies/">{e(t["policy"])}</a></p>'
            f'<div class="ckb-opts" id="ckb-opts" hidden>{opt("necessary", "checked disabled")}{opt("analytics")}{opt("marketing")}</div>'
            f'<div class="ckb-b"><button class="ckb-btn" type="button" data-ck="reject">{e(t["reject"])}</button><button class="ckb-btn" type="button" data-ck="accept">{e(t["accept"])}</button>'
            f'<button class="ckb-btn ckb-l" type="button" data-ck="custom">{e(t["customise"])}</button><button class="ckb-btn" type="button" data-ck="save" hidden>{e(t["save"])}</button></div></div>\n'
            '<script src="/assets/tag.js" defer></script>')


def shell_ml(C, P, path, meta, body, extra_head="", extra_foot="", cls="", langs=None, sector=""):
    """sector: key of the sector a page belongs to (wine, food, ...). assets/form.js remembers it for the visit and saves it with a request."""
    s, ui = C["site"], C["ui"]; url = pub(C, C["lang"], path[len(P) - 1:]) if path.endswith("/") else s["url"].rstrip("/") + path
    ui = dict(ui, sustain=C["sustainability"]["nav"])
    studio = (f'<a class="price" href="{e(studio_link(C, "header"))}">{e(ui["studioNav"])}</a>' if s.get("studioUrl") else "")
    # narrow screens (menu collapsed): a compact studio button next to "Get your price", outside the menu
    scta = (f'<a class="scta" href="{e(studio_link(C, "header-compact"))}" data-loc="header"><span class="l">{e(ui["studioNav"])}</span><span class="s">Studio</span> ↗</a>' if s.get("studioUrl") else "")
    nav = studio + f'<a class="price" href="{P}quote/">{e(ui["priceNav"])}</a>' + "".join(f'<a href="{h}">{e(ui[k])}</a>' for k, h in (("sectors", f"{P}#sectors"), ("technologies", f"{P}technologies/"), ("work", f"{P}work/"), ("sustain", f"{P}sustainability/"), ("about", f"{P}about/"), ("contact", f"{P}contact/")))
    contact = "".join(f"<li>{x}</li>" for x in (
        *[f'<strong>{e(n)}</strong><br>' + "<br>".join(e(l) for l in ls) + (f'<br>{e(ui["vat"])} {e(s["vatID"][2:] if C["lang"] == "it" else s["vatID"])}' if n == s["legalName"] else "") for _, n, ls in office_cards(C)], f'<a href="mailto:{e(s["email"])}">{e(s["email"])}</a>' if s["email"] else "", f'<a href="tel:{e(s["phone"].replace(" ", ""))}">{e(s["phone"])}</a>' if s["phone"] else "",
        f'<a href="{e(wa_url(C))}" target="_blank" rel="noopener">WhatsApp</a>' if s.get("whatsapp") else "",
        f'<a href="{e(s["linkedin"])}" rel="noopener">LinkedIn</a>' if s["linkedin"] else "", f'<a href="{e(s["instagram"])}" rel="noopener">Instagram</a>' if s["instagram"] else "") if x)
    secs = "".join(f'<li><a href="{P}{x["slug"]}/">{e(x["title"])}</a></li>' for x in C["sectors"])
    B2B = ("industrial-label-supply", "clp-chemical-labels", "variable-data-labels", "multilayer-booklet-labels", "barcode-logistics-labels", "private-label-labels", "blank-labels-rolls", "ppwr-label-data-sheets")   # pages for industrial buyers, linked from every page
    ld = {x["slug"]: x for x in C["landings"]}
    ind = "".join(f'<li><a href="{P}{k}/">{e(ld[k]["h1"])}</a></li>' for k in B2B if k in ld)
    settings_link = f' / <a href="{P}cookies/#settings" data-ck="open">{e(C["consent"]["settings"])}</a>' if tracking(C) else ""
    return f'''<!doctype html>
<html lang="{C["lang"]}">
<head>
<meta charset="utf-8">
{tag_head(C)}<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(meta["title"])}</title>
<meta name="description" content="{e(meta["description"])}">
<link rel="canonical" href="{url}">
{seo_extra(C, P, path, meta, langs)}
{'<meta name="robots" content="noindex">' if s["noindex"] else ""}
<meta property="og:type" content="website"><meta property="og:title" content="{e(meta["title"])}"><meta property="og:description" content="{e(meta["description"])}"><meta property="og:url" content="{url}"><meta property="og:image" content="{s["url"].rstrip("/")}/assets/macro-1.webp">
<meta name="theme-color" content="#F4F4F0">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preload" as="font" type="font/woff2" href="/assets/fonts/Archivo-100-900-latin.woff2" crossorigin>
<style>{rd("assets/fonts.css")}</style>
<link rel="stylesheet" href="/assets/ml.css">
{lang_hint(C)}{extra_head}
</head>
<body class="{cls}"{f' data-sector="{e(sector)}"' if sector else ""}>
<header class="nav2" id="nav2">
  <a class="logo" href="{P}" aria-label="UltraPixel"><img src="/assets/logo.png" alt="UltraPixel" width="370" height="133"></a>
  <nav id="nav">{nav}<a class="only-m" href="{P}samples/">{e(ui["requestSamples"])} ↗</a><div class="mlsw" aria-label="{e(ui["language"])}">{"".join(f"""<a href="{lhref(l, path, P, langs)}" hreflang="{l}" lang="{l}"{' aria-current="true"' if l == C["lang"] else ""}>{l.upper()}</a>""" for l in LANGS)}</div></nav>
  <div class="right">{scta}<a class="pcta" href="{P}quote/"><span class="l">{e(ui["priceCta"])}</span><span class="s">{e(ui["priceShort"])}</span> ↗</a><div class="lsw" aria-label="{e(ui["language"])}">{"".join(f"""<a href="{lhref(l, path, P, langs)}" hreflang="{l}" lang="{l}"{' aria-current="true"' if l == C["lang"] else ""}>{l.upper()}</a>""" for l in LANGS)}</div>
  <a class="cta" href="{P}samples/">{e(ui["requestSamples"])} ↗</a></div>
  <button class="burger" id="burger" aria-expanded="false" aria-controls="nav">{e(ui["menu"])}</button>
</header>
<main>
{body}
</main>
<hr class="spl">
<div class="partner2"><p class="mi">{e(C["home"]["partner"]["q"])}</p><a class="cta" href="{P}partners/">{e(C["home"]["partner"]["cta"])} →</a></div>
<hr class="spl">
<footer class="ftr2">
  <div class="cols">
    <div><span class="mi">{e(s["name"])}</span><ul>{contact}</ul></div>
    <div><span class="mi">{e(ui["sectors"])}</span><ul>{secs}</ul></div>
    {f'<div><span class="mi">{e(ui["industryNav"])}</span><ul>{ind}</ul></div>' if ind else ""}
    <div><span class="mi">{e(ui["index"])}</span><ul>{f'<li><a href="{P}{C["designNav"][1]}/">{e(C["designNav"][0])}</a></li>' if C.get("designNav") else ""}<li><a href="{P}technologies/">{e(ui["technologies"])}</a></li><li><a href="{P}work/">{e(ui["work"])}</a></li><li><a href="{P}sustainability/">{e(C["sustainability"]["nav"])}</a></li><li><a href="{P}about/">{e(ui["about"])}</a></li>{f'<li><a href="{P}blog/">{e(C["blogNav"])}</a></li>' if C.get("blogNav") else ""}<li><a href="{P}contact/">{e(ui["contact"])}</a></li></ul></div>
    <div><span class="mi">{e(ui["contact"])}</span><ul><li><a href="{P}samples/">{e(ui["requestSamples"])}</a></li><li><a href="{P}contact/?topic=quote">{e(ui["requestQuote"])}</a></li><li><a href="{P}partners/">{e(ui["partners"])}</a></li></ul></div>
  </div>
  <img class="flogo" src="/assets/logo.png" alt="UltraPixel" width="370" height="133" loading="lazy">
  <p class="mi dim legal">© {e(s["legalName"])} / {e(s["address"])} / <a href="{P}privacy/">{e(ui["privacy"])}</a> / <a href="{P}terms/">{e(ui["terms"])}</a> / <a href="{P}cookies/">{e(ui["cookies"])}</a>{settings_link}</p>
  <p class="mi dim legal langs">{" / ".join(f"""<a href="{lhref(l, path, P, langs)}" hreflang="{l}"{' aria-current="true"' if l == C["lang"] else ""}>{LANG_NAMES[l]}</a>""" for l in LANGS)}</p>
</footer>
<script src="/assets/ml.js" defer></script><script src="/assets/lead.js" defer></script><script src="/assets/form.js" defer></script><script src="/assets/analytics.js" defer data-endpoint="{e(s["analyticsEndpoint"])}" data-lang="{C["lang"]}"></script>
{consent_ml(C, P)}
{extra_foot}
</body>
</html>
'''


def top(eyebrow, h2, p="", cls="h2"):
    return f'<header class="top"><span class="mi">{e(eyebrow)}</span><h2 class="{cls} rv">{e(h2)}</h2>{f"<p class=lead>{e(p)}</p>" if p else ""}</header>'


def talk_ml(C, P, quote_href=None):
    ui, h = C["ui"], C["home"]
    return (f'<hr class="spl"><section class="sec talk"><h2 class="mega rv">{e(h["contact"]["h2a"])} <span>{e(h["contact"]["h2b"])}</span></h2>'
            f'<div class="ctas" style="margin-top:clamp(28px,4vw,56px)"><a class="cta pill" href="{e(quote_href or f"{P}contact/?topic=quote")}">{e(ui["requestQuote"])} ↗</a><a class="cta pill ghost" href="{P}samples/">{e(ui["requestSamples"])} ↗</a>'
            f'<a class="cta" href="{P}contact/?topic=specialist">{e(ui["talkSpecialist"])} →</a></div></section>')


def viz(C, x):
    ui = C["ui"]
    hi = C.get("sectorPages", {}).get(x["key"], {}).get("heroImg")
    if hi:
        return f'<div class="viz photo" data-light data-k="{x["key"]}"><img class="cover" src="/assets/{e(hi)}" alt="{e(ui["sectorAlt"].format(x["title"]))}" loading="lazy" data-par><span class="mi tagc">{e(ui["illustrative"])}</span><span class="mi code">{e(x["matter"])}</span></div>'
    if x["key"] == "wine":
        inner = f'<img class="flat" src="/assets/final.webp" alt="{e(ui["conceptAlt"])}" loading="lazy" width="1500" height="1000" data-par>'; tag = ui["conceptLabel"]
    else:
        pos, svg = LABELS[x["key"]]; tag = ui["illustrative"]
        inner = f'<div class="obj" data-par><img src="/assets/c-{x["key"]}.webp" alt="{e(ui["sectorAlt"].format(x["title"]))}" loading="lazy" width="600" height="920"><div class="lb wrapc" style="{pos}">{svg}</div></div>'
    return f'<div class="viz mat-{x["key"]}" data-light data-k="{x["key"]}">{inner}<span class="mi tagc">{e(tag)}</span><span class="mi code">{e(x["matter"])}</span></div>'


def net_map(C):
    import math
    m = json.loads(rd("src/map-fine.json")); tx, ty = m["tx"], m["ty"]; out = ""
    for i, (ang, L, bend) in enumerate(((178, 300, 22), (152, 330, -26), (124, 300, 20), (96, 250, -16), (62, 320, 24), (32, 300, -22), (-24, 260, 18), (-52, 210, -14), (206, 290, -20))):
        a = math.radians(ang); x2, y2 = tx + L * math.cos(a), ty - L * math.sin(a)
        cx, cy = (tx + x2) / 2 - bend * math.sin(a), (ty + y2) / 2 - bend * math.cos(a)
        dd = f"M{tx} {ty}Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}"
        out += f'<path class="path" d="{dd}"/><path class="pulse" d="{dd}" style="animation-delay:{-i*0.47:.2f}s"/>'
    return (f'<svg viewBox="0 0 {m["W"]} {m["H"]}" role="img" aria-label="Europe drawn in points, with Trieste as the node of origin">'
            f'<defs><linearGradient id="specg" gradientUnits="userSpaceOnUse" x1="{tx-330}" x2="{tx+330}" y1="0" y2="0"><stop offset="0" stop-color="#22B8D6"/><stop offset=".4" stop-color="#6F5BE8"/><stop offset=".65" stop-color="#D9438F"/><stop offset="1" stop-color="#EBA43A"/></linearGradient></defs>'
            f'<path class="dots" d="{m["d"]}"/>{out}<circle class="node" cx="{tx}" cy="{ty}" r="7"/><circle cx="{tx}" cy="{ty}" r="3.4" fill="#101214"/>'
            f'<text x="{tx+12}" y="{ty+20}" font-family="DM Mono,monospace" font-size="11" letter-spacing="1.6" fill="#101214">TRIESTE</text></svg>')


def studio_home(C, P):
    """Homepage section on UltraPixel Studio (after the sectors, before the technologies). Texts: content/tools.json labelDesign.<lang>.home,
    taken from the label design page; image: labelDesign.homeImage (only an image already approved for the label design page)."""
    sh = C.get("studioHome")
    if not sh or not C["site"].get("studioUrl"):
        return ""
    u, img, slug = sh["home"], sh.get("image", ""), sh["slug"]
    steps = "".join(f'<li><b class="mi">{i:02d}</b><span>{e(x)}</span></li>' for i, x in enumerate(u["steps"], 1))
    fig = (f'<figure class="stu-f" data-light><img src="/assets/{e(img)}" alt="{e(u["alt"])}" loading="lazy" width="900" height="1125"></figure>' if img else "")
    return (f'<section class="sec stu{"" if img else " noimg"}" id="studio" aria-labelledby="stu-h"><div class="stu-t">'
            f'<span class="mi">UltraPixel Studio</span><h2 class="h2 rv" id="stu-h">{e(u["h2a"])} <span>{e(u["h2b"])}</span></h2>'
            f'<p class="lead">{e(u["p"])}</p><ol class="stu-s">{steps}</ol>'
            f'<div class="ctas"><a class="cta pill spec" href="{e(studio_link(C, "home-studio"))}" data-loc="home-studio">{e(C["ui"]["studioNav"])} ↗</a>'
            f'<a class="cta" href="{P}{slug}/">{e(u["how"])} →</a></div><p class="mi dim stu-ai">{e(u["ai"])}</p></div>{fig}</section>\n<hr class="spl">')


def home_ml(C, P):
    h, ui = C["home"], C["ui"]; he = h["hero"]
    hero = (f'<div class="panel hero on" data-c="0"><span class="mono">{e(he["tag"])}</span><h1>{e(he["h1a"])} <em>{e(he["h1b"])}</em></h1><p>{e(he["sub"])}</p>'
            f'<div class="ctas"><a class="cta pill" href="{P}contact/">{e(ui["talkToUs"])} →</a>'
            + (f'<a class="cta pill spec" href="{e(studio_link(C, "home-hero"))}" data-loc="home-hero">{e(ui["studioNav"])} ↗</a>' if C["site"].get("studioUrl") else "")
            + f'<a class="cta pill ghost" href="{P}samples/">{e(ui["requestSamples"])} ↗</a><a class="cta" href="{P}work/">{e(ui["exploreWork"])} ↗</a></div>'
            f'<div class="sys"><span class="mi">{e(he["chain"])}</span><span class="mi dim">{e(he["sectors"])}</span></div></div>')
    rail = '<div class="rail" id="rail">' + "".join(f'<span data-c="{i+1}">{i+1:02d} {e(n.upper())}</span>' for i, n in enumerate(h["rail"])) + '</div><span class="mi tag-sys">UP / SEQ 01–08</span>'
    fm = C["film"]; panels = ""
    for i, (mono, h2, pp, small) in enumerate(fm["panels"]):
        extra = (f'<span class="mat" id="mat">{e(fm["mats"][0])}</span>' if i == 0 else '<div class="chips" id="chips"></div>' if i == 1 else "")
        text = "<br>".join(e(x) for x in fm["measure"]) if i == 6 else e(pp)
        panels += f'<div class="panel" data-c="{i+1}"><span class="mono">{e(mono)}</span><h2>{e(h2)}</h2><p>{text}</p>{extra}{f"<small>{e(small)}</small>" if small else ""}</div>\n  '
    fv = FILM.get(C["lang"], FILM[""])
    geo = (f'<style>#film .rig{{width:{fv["g"][0]}px;height:{fv["g"][1]}px;transform-origin:{fv["g"][2]}px {fv["g"][3]}px}}'
           f'#film .label{{left:{fv["g"][2] - fv["g"][4] / 2}px;top:{fv["g"][3] - fv["g"][5] / 2}px;width:{fv["g"][4]}px;height:{fv["g"][5]}px}}'
           f'#film .shadow{{left:{fv["g"][2] - fv["g"][4] * .4}px;top:{fv["g"][3] - fv["g"][5] * .38}px;width:{fv["g"][4] * .8}px;height:{fv["g"][5] * .8}px;border-radius:46%;filter:blur(30px)}}'
           f'#film.rdy #m0{{background-image:url({fv["a"]}/sheet.jpg)}}#film.rdy .relit{{-webkit-mask-image:url({fv["a"]}/final.webp);mask-image:url({fv["a"]}/final.webp)}}#film.rdy .glint{{-webkit-mask-image:url({fv["a"]}/gold.webp);mask-image:url({fv["a"]}/gold.webp)}}'
           f'#film.rdy .curve{{-webkit-mask-image:url({fv["a"]}/final.webp);mask-image:url({fv["a"]}/final.webp)}}</style>')
    film = (rd("src/film.html").replace("{{SRCSET}}", f'{fv["a"]}/final-s.webp {fv["sw"]}w, {fv["a"]}/final.webp {fv["vb"].split()[2]}w').replace("{{SIZES}}", fv["sz"]).replace("{{QC}}", "".join(f'<div class="qc" style="left:{x}%;top:{y}%" data-y="{y / 100}"></div>' for x, y in fv["qc"])).replace("{{A}}", fv["a"]).replace("{{VB}}", fv["vb"]).replace("{{DIE}}", rd(fv["die"]).strip())
            .replace("{{G}}", ",".join(str(x) for x in fv["g"])).replace("{{GEO}}", geo).replace("{{HERO}}", hero).replace("{{RAIL}}", rail).replace("{{PANELS}}", panels)
            .replace("{{SCROLL}}", e(ui["scroll"])).replace("{{MATS}}", e(json.dumps(fm["mats"] + fm["mats"][:1], ensure_ascii=False))))
    an = h["anatomy"]
    pins = "".join(f'<span class="pin" data-i="{i}" style="left:{x}%;top:{y}%">{i+1}</span>' for i, (_, _, x, y) in enumerate(an["items"]))
    lis = "".join(f'<li data-i="{i}"><b>{i+1:02d}</b><strong>{e(a)}</strong><span>{e(b)}</span></li>' for i, (a, b, _, _) in enumerate(an["items"]))
    scenes = "".join(
        f'<a class="scene" href="{P}{x["slug"]}/">{viz(C, x)}<div class="say"><span class="mi">{i+1:02d}</span><h3 class="rv">{e(x["title"])}</h3><p>{e(x["copy"])}</p><span class="cta">{e(h["sectors"]["enter"])} →</span></div></a>'
        for i, x in enumerate(C["sectors"]))
    def num(a):
        d = "".join(ch for ch in a if ch.isdigit())
        return f'<b data-count="{d}" data-suf="{e(a[len(d):])}">{e(a)}</b>' if a[:1].isdigit() else f"<b>{e(a)}</b>"
    nums = "".join(f'<div>{num(a)}<span class="mi">{e(b)}</span></div>' for a, b in h["numbers"])
    tech = {t["id"]: t for t in C["technologies"]["items"]}; lab = h["lab"]; r = random.Random(4)
    datam = "".join(f'<b>N° {i:04d}</b> / LOT 000000 / SN {r.randrange(16**4):04X}-{r.randrange(16**4):04X} / ' for i in range(1, 90))
    tabs = "".join(f'<button role="tab" data-t="{i}" data-cap="LAB / {i+1:02d} — {e(g[0].upper())}" aria-selected="{"true" if i == 0 else "false"}">{e(g[0])}<i>{len(g[1]):02d}</i></button>' for i, g in enumerate(lab["groups"]))
    macros = "".join((f'<img data-t="{i}" class="{"on" if i == 0 else ""}" src="/assets/{g[2]}" alt="{e(g[0])} macro" loading="lazy" width="1400" height="1050">' if g[2] else f'<div data-t="{i}" class="datam">{datam}</div>') for i, g in enumerate(lab["groups"]))
    lists = "".join(f'<div data-t="{i}" class="{"on" if i == 0 else ""}">' + "".join(f'<div class="row" id="{k}"><strong>{e(tech[k]["title"])}</strong><span>{e(tech[k]["text"])}</span></div>' for k in g[1]) + "</div>" for i, g in enumerate(lab["groups"]))
    c = h["colour"]
    flow = "".join(f'<span class="mi">{e(x)}</span>' + ('<span class="mi">→</span>' if i < len(c["flow"]) - 1 else "") for i, x in enumerate(c["flow"]))
    curve = ('<svg class="curve" viewBox="0 0 1200 300" role="img" aria-label="A measured spectral curve drawn over its reference">'
             '<defs><linearGradient id="specc" gradientUnits="userSpaceOnUse" x1="40" x2="1160" y1="0" y2="0"><stop offset="0" stop-color="#6F5BE8"/><stop offset=".3" stop-color="#22B8D6"/><stop offset=".62" stop-color="#EBA43A"/><stop offset="1" stop-color="#D9438F"/></linearGradient></defs>'
             '<path class="ref" d="M40 250C200 246 300 236 420 200S600 70 760 52S1000 44 1160 40"/><path class="mea" pathLength="1" d="M40 252C200 247 300 239 420 204S600 74 760 55S1000 46 1160 43"/>'
             + "".join(f'<text x="{40+i*373.3:.0f}" y="290" text-anchor="{"start" if i == 0 else "end" if i == 3 else "middle"}">{400+i*100} NM</text>' for i in range(4)) + "</svg>")
    show = "".join(
        f'<figure class="rv"><div class="im" data-light><img src="/assets/{e(w["image"])}" alt="{e(w["title"])}" loading="lazy" width="720" height="900" data-par></div>'
        f'<figcaption><span class="mi">UP / {i+1:03d}</span><span class="t">{e(w["title"])}</span><span class="mi c">{e(" + ".join(w["finishes"]))}{" · " + e(w["badge"]) if w.get("badge") else ""}</span></figcaption></figure>'
        for i, w in enumerate(C["work"]["items"][:h.get("workCount", 6)]))
    soc = "".join(f'<figure><img src="/assets/{e(t["image"])}" alt="{e(t["caption"])}" loading="lazy" width="720" height="900"><figcaption><span class="mi">{e(t["caption"])}</span><span class="mi dim">{e(t.get("badge", ""))}</span></figcaption></figure>' for t in C["social"])
    po = h["position"]
    body = f'''{film}
<hr class="spl">
<section class="sec w">{top(an["eyebrow"], an["h2"], an["p"])}
 <div class="anat" id="anat"><figure><img src="{fv["a"]}/final.webp" alt="UltraPixel label with numbered callouts" loading="lazy" width="{fv["vb"].split()[2]}" height="{fv["vb"].split()[3]}">{pins}</figure><ol>{lis}</ol></div>
</section>
<hr class="spl">
<section class="sec" id="sectors">{top(h["sectors"]["eyebrow"], h["sectors"]["h2"], h["sectors"]["p"])}{scenes}</section>
<hr class="spl">{studio_home(C, P)}
<section class="sec w"><div class="net"><h2 class="mega rv">{e(po["mega"])}</h2>
 <div class="txt"><span class="mi">{e(po["chain"])}</span><p class="lead" style="color:var(--ink)">{e(po["h2"])}</p><p class="lead">{e(po["p"])}</p><span class="mi dim">{e(po["tag"])}</span></div>{net_map(C)}</div></section>
<hr class="spl">
<section class="sec t"><div class="nums">{nums}</div></section>
<hr class="spl">
<section class="sec w">{top(lab["eyebrow"], h["tech"]["h2"])}
 <div class="lab"><div class="tabs" role="tablist">{tabs}</div><div class="stage2" data-light>{macros}</div>
 <div class="cap"><span class="mi">LAB / 01 — {e(lab["groups"][0][0].upper())}</span><span class="mi dim">{e(lab["macro"])}</span></div><div class="list">{lists}</div></div>
 <p style="margin-top:clamp(28px,4vw,56px)"><a class="cta" href="{P}technologies/">{e(ui["allTechnologies"])} →</a></p>
</section>
<hr class="spl">
<section class="sec t"><div class="split"><div class="a"><span class="mi">{e(C["sustainability"]["home"]["eyebrow"])}</span><h2 class="h2 rv" style="margin-top:16px;font-size:clamp(30px,3.8vw,60px)">{e(C["sustainability"]["home"]["h2"])}</h2></div>
 <div class="b"><p class="lead">{e(C["sustainability"]["home"]["p"])}</p><p style="margin-top:22px"><a class="cta" href="{P}sustainability/">{e(C["sustainability"]["home"]["cta"])} →</a></p></div></div></section>
<hr class="spl">
<section class="sec"><span class="mi">{e(c["eyebrow"])}</span><h2 class="mega rv" style="margin-top:18px">{e(c["mega"])}</h2><p class="lead" style="margin-top:18px;color:var(--ink)">{e(c["h2"])}</p>
 <div class="flow">{flow}</div>{curve}<ul class="pts">{"".join(f'<li class="mi">{e(x)}</li>' for x in c["points"])}</ul></section>
<hr class="spl">
<section class="sec w">{top(h["work"]["eyebrow"], h["work"]["h2"])}<div class="show">{show}</div>
 <p style="margin-top:clamp(40px,6vw,90px)"><a class="cta" href="{P}work/">{e(ui["allWork"])} →</a></p></section>
<hr class="spl">
<section class="sec callx"><h2 class="mega rv">{e(h["samples"]["h2"])}</h2><p class="lead">{e(h["samples"]["p"])}</p><div><a class="cta pill" href="{P}samples/">{e(ui["requestSamples"])} ↗</a></div></section>
{talk_ml(C, P)}
<hr class="spl">
<section class="sec w about"><span class="mi" style="display:block;margin-bottom:26px">{e(h["about"]["eyebrow"])}</span><p class="rv">{e(h["about"]["p1"])}</p><p class="rv">{e(h["about"]["p2"])}</p><p style="margin-top:30px"><a class="cta" href="{P}about/">{e(ui["discover"])} →</a></p></section>
<hr class="spl">
<section class="sec t"><span class="mi" style="display:block;margin-bottom:26px">{e(h["social"]["eyebrow"])}</span><div class="soc">{soc}</div></section>'''
    return shell_ml(C, P, P, h["meta"], body,
                    extra_head=f'<style>{rd("src/film.css")}</style><link rel="preload" as="image" href="{fv["a"]}/final.webp" imagesrcset="{fv["a"]}/final-s.webp {fv["sw"]}w, {fv["a"]}/final.webp {fv["vb"].split()[2]}w" imagesizes="{fv["sz"]}" fetchpriority="high">',
                    extra_foot='<script src="/assets/film.js" defer></script>')


def frame(C, code, caption, image="", note=""):
    if image:
        return f'<figure class="frame has"><img src="/assets/{e(image)}" alt="{e(caption)}" loading="lazy">{f"""<figcaption class="mi">{e(code)} · {e(note)}</figcaption>""" if note else ""}</figure>'
    return f'<figure class="frame"><b>{e(code)}</b><span>{e(caption)}</span><span class="mi dim">{e(C["wine"]["slot"])}</span></figure>'


def wine_ads_ml(C, P, sq):
    """Top of the wine page for visitors who come from ads (content wine.ads, only in the languages listed in wine.ads.langs):
    three reasons, a strip of finished work, a short samples request form, the pair of hero buttons halfway down the long content
    and, on phones, a request bar fixed to the bottom of the screen. Returns None where it is not published."""
    a, s, ui, f = C["wine"].get("ads"), C["site"], C["ui"], C["form"]
    if not a or C["lang"] not in a.get("langs", []):
        return None
    he = C["wine"]["hero"]; samples = f"{P}samples/?sector={sq}"
    pair = f'<div class="ctas"><a class="cta pill" href="{samples}">{e(he["cta1"])} ↗</a><a class="cta pill ghost" href="{P}quote/">{e(he["cta2"])} ↗</a></div>'
    reasons = (f'<section class="sec w adr" aria-label="{e(a["reasonsLabel"])}"><div class="trio">'
               + "".join(f'<div><h3>{e(t)}</h3><p>{e(p)}</p></div>' for t, p in a["reasons"]) + '</div></section><hr class="spl">')
    work = (f'<section class="sec adw"><header class="adw-h"><span class="mi">{e(a["workEyebrow"])}</span><a class="cta" href="{P}work/">{e(a["workLink"])} →</a></header>'
            f'<div class="adw-s">' + "".join(f'<figure><img data-src="/assets/{e(img)}" alt="{e(cap)}" decoding="async" width="480" height="600"><noscript><img src="/assets/{e(img)}" alt="{e(cap)}" width="480" height="600"></noscript><figcaption class="mi">{e(cap)}</figcaption></figure>' for img, cap in a["shots"])
            + '</div></section><hr class="spl">')
    form = ""
    if FORM_ENDPOINT or s["formEndpoint"]:
        wa = (f'<a class="adf-wa" href="{e(wa_url(C))}" target="_blank" rel="noopener">{e(a["formWhatsapp"])}</a>' if s.get("whatsapp") else "")
        form = (f'<section class="sec w adf" id="ad-form"><div class="split"><div class="a"><h2 class="h2">{e(a["formH2"])}</h2><p class="lead">{e(a["formP"])}</p></div>'
                f'<div class="b"><form class="form" data-form data-here data-track="ads-wine" {form_data(C, a["formSent"])}>'
                f'<label>{e(f["name"])}<input name="name" autocomplete="name" required></label><label>{e(f["email"])}<input name="email" type="email" autocomplete="email" required></label>'
                f'<label class="full">{e(a["formMessage"])}<textarea name="message" required></textarea></label>'
                f'<input type="hidden" name="request_type" value="samples"><input type="hidden" name="sector" value="wine"><input type="hidden" name="company" value="{e(a["formCompany"])}">{HIDDEN()}'
                f'<div class="full adf-go"><button class="cta pill" type="submit">{e(a["formSend"])} ↗</button>{wa}</div><p class="form-msg mi" hidden></p></form></div></div></section><hr class="spl">')
    mid = f'<section class="sec adm"><span class="mi">{e(a["midLabel"])}</span>{pair}</section><hr class="spl">'
    bar = f'<div class="adbar" id="adbar" hidden><a class="cta pill" href="{samples}">{e(a["sticky"])} ↗</a></div>'
    return {"top": reasons + work + form, "mid": mid, "midAfter": a.get("midAfterScene", 5), "bar": bar}


def wine_ml(C, P, x):
    w, ui = C["wine"], C["ui"]; he = w["hero"]
    sq = x["title"].replace("&", "%26").replace(" ", "+")
    ads = wine_ads_ml(C, P, sq)
    qh = f"{P}quote/" if ads else f"{P}contact/?topic=quote&sector={sq}"
    fl = (f'<div class="wphoto" data-light><img src="/assets/{e(he["image"])}" alt="Wine and spirits bottles with textured, foiled labels" width="1800" height="1200" data-par></div>' if he.get("image")
          else '<div class="float" id="float"><div class="tilt"><img src="/assets/final.webp" alt="UltraPixel wine label" width="1500" height="1000"><div class="gl"></div></div></div>')
    hero = (f'<section class="whero{" ph" if he.get("image") else ""}">{fl}'
            f'<div class="say"><span class="mi">{e(he["sector"])}</span><h1><span class="xl">{e(he["xl"])}</span> <span class="sub">{e(he["subh"])}</span></h1><p class="lead">{e(he["lead"])}</p>'
            f'<div class="ctas"><a class="cta pill" href="{P}samples/?sector={sq}">{e(he["cta1"])} ↗</a><a class="cta pill ghost" href="{qh}">{e(he["cta2"])} ↗</a></div></div>'
            f'<div class="meta"><span class="mi">{e(he["system"])}</span><span class="mi dim">{e(ui["conceptLabel"])}</span></div></section>')
    who = "".join(f'<div><h3 class="rv">{e(a)}</h3><p>{e(b)}</p></div>' for a, b in w["for"]["items"])
    scenes = ""
    for i, it in enumerate(w["finish"]["items"]):
        real = it.get("image", ""); note = ""
        codes = f'<div class="codes"><span class="mi">{e(it["shot"])}</span>{note}</div>'
        ov = f'<div class="ov"><span class="mi">{e(ui["material"])} {i+1:02d} / {len(w["finish"]["items"]):02d}</span><h2 class="rv">{e(it["title"])}</h2><p>{e(it["text"])}</p></div>'
        if it["fx"] == "cut" and not real:
            scenes += (f'<section class="ms cut">{codes}<div class="dieb"><img src="/assets/final.webp" alt="" loading="lazy"><svg viewBox="0 0 1500 1000" aria-hidden="true"><defs><linearGradient id="specd" gradientUnits="userSpaceOnUse" x1="0" x2="1500" y1="0" y2="1000"><stop offset="0" stop-color="#22B8D6"/><stop offset=".4" stop-color="#6F5BE8"/><stop offset=".7" stop-color="#D9438F"/><stop offset="1" stop-color="#EBA43A"/></linearGradient></defs>'
                       f'<path pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" d="{rd("src/die.txt")}"/></svg></div>{ov}</section>')
        else:
            scenes += f'<section class="ms {it["fx"]}" data-light>{codes}<img class="bgi" src="/assets/{e(real or it["macro"])}" alt="{e(it["title"])}" loading="lazy">{ov}</section>'
        if ads and i + 1 == ads["midAfter"]:   # the pair of hero buttons halfway down the long content
            scenes += ads["mid"]
    m, r, pr, g, fq = w["materials"], w["runs"], w["process"], w["gallery"], w["faq"]
    body = (hero + '<hr class="spl">' + (ads["top"] if ads else "") +
            f'<section class="sec w">{top(w["for"]["eyebrow"], w["for"]["h2"])}<div class="trio">{who}</div></section><hr class="spl">'
            f'<section class="sec">{top(w["finish"]["eyebrow"], w["finish"]["h2"])}</section>{scenes}'

            f'<section class="sec"><div class="split"><div class="a"><span class="mi">{e(m["eyebrow"])}</span><h2 class="h2 rv" style="margin:18px 0 22px">{e(m["h2"])}</h2><p class="lead">{e(m["p"])}</p>'
            f'<ul class="rows big" style="margin-top:34px">{"".join(f"<li>{e(i)}</li>" for i in m["items"])}</ul></div><div class="b">{frame(C, m["shot"], m["h2"], m.get("image", ""), m.get("note", ""))}</div></div></section><hr class="spl">'
            f'<section class="sec w"><div class="split r"><div class="a"><span class="mi">{e(r["eyebrow"])}</span><h2 class="h2 rv" style="margin:18px 0 30px">{e(r["h2"])}</h2><div class="rows">{"".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in r["items"])}</div></div>'
            f'<div class="b">{frame(C, r["shot"], r["h2"], r.get("image", ""), r.get("note", ""))}</div></div></section><hr class="spl">'
            f'<section class="sec">{top(pr["eyebrow"], pr["h2"])}<ol class="steps">{"".join(f"<li><h3>{e(a)}</h3><p>{e(b)}</p></li>" for a, b in pr["steps"])}</ol></section><hr class="spl">'
            f'<section class="sec w">{top(g["eyebrow"], g["h2"])}<div class="hang">{"".join(frame(C, *s) for s in g["shots"])}</div></section><hr class="spl">'
            f'<section class="sec callx"><h2 class="mega rv">{e(w["kit"]["h2"])}</h2><p class="lead">{e(w["kit"]["p"])}</p><div><a class="cta pill" href="{P}samples/?sector={sq}">{e(w["kit"]["cta"])} ↗</a></div></section><hr class="spl">'
            f'<section class="sec w">{top(fq["eyebrow"], fq["h2"])}<div class="faq">{"".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in fq["items"])}</div></section>'
            + talk_ml(C, P, qh if ads else None))
    ld = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in fq["items"]]}, ensure_ascii=False)
    return shell_ml(C, P, f'{P}{x["slug"]}/', w["meta"], body, extra_head=f'<script type="application/ld+json">{ld}</script>', sector=x["key"],
                    extra_foot=(ads["bar"] + '<script src="/assets/adbar.js" defer></script>') if ads else "")


# the master design system is applied to the homepage and Wine & Spirits first


# ---------------------------------------------------------------- pages
def faq_block(C, items):
    return '<div class="faq">' + "".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in items) + "</div>"


def faq_ld(items):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in items]}, ensure_ascii=False) + "</script>"


def tech_links(C, P, names):
    ids = {t["title"]: t["id"] for t in C["technologies"]["items"]}
    return '<div class="tl">' + "".join(f'<a class="cta" href="{P}technologies/#{ids[n]}">{e(n)} →</a>' for n in names) + "</div>"


def kit(C, P, sector=""):
    h, ui = C["home"], C["ui"]; q = f'?sector={sector.replace("&", "%26").replace(" ", "+")}' if sector else ""
    return (f'<section class="sec callx"><h2 class="mega rv">{e(h["samples"]["h2"])}</h2><p class="lead">{e(h["samples"]["p"])}</p>'
            f'<div><a class="cta pill" href="{P}samples/{q}">{e(ui["requestSamples"])} ↗</a></div></section>')


def sector_ml(C, P, x, n):
    """Food, Cosmetics, Industrial and Pharma: one structure, a different visual physics each (body class phys-<key>)."""
    ui, d = C["ui"], C["sectorPages"][x["key"]]; sq = x["title"].replace("&", "%26").replace(" ", "+")
    hero = (f'<section class="shero"><div class="say"><span class="mi">{e(ui["sector"])} / {n:02d}</span>'
            f'<h1><span class="xl">{e(d["xl"])}</span> <span class="sub">{e(d["sub"])}</span></h1><p class="lead">{e(d["answer"])}</p>'
            f'<div class="ctas"><a class="cta pill" href="{P}samples/?sector={sq}">{e(ui["requestSamples"])} ↗</a><a class="cta pill ghost" href="{P}contact/?topic=quote&sector={sq}">{e(ui["requestQuote"])} ↗</a></div></div>'
            f'{viz(C, x)}<div class="motif" aria-hidden="true"></div></section>')
    body = (hero + '<hr class="spl">'
            f'<section class="sec w">{top(ui["applications"], d["appsH"])}<ul class="rows big">{"".join(f"<li>{e(i)}</li>" for i in d["apps"])}</ul></section><hr class="spl">'
            f'<section class="sec"><div class="split"><div class="a"><span class="mi">{e(ui["materials"])}</span><h2 class="h2 rv" style="margin:18px 0 22px">{e(d["matsH"])}</h2><p class="lead">{e(d["matsP"])}</p>'
            f'<ul class="rows big" style="margin-top:34px">{"".join(f"<li>{e(i)}</li>" for i in d["mats"])}</ul></div><div class="b">{frame(C, *d["shots"][1])}</div></div></section><hr class="spl">'
            f'<section class="sec w">{top(ui["problems"], x["title"] + ".")}<div class="rows two">{"".join(f"<div><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in d["problems"])}</div>'
            f'<div style="margin-top:clamp(34px,5vw,70px)"><span class="mi">{e(ui["technologies"])}</span>{tech_links(C, P, d["tech"])}</div></section><hr class="spl">'
            f'<section class="sec">{top(ui["specify"], ui["specifyH"])}<ol class="check">{"".join(f"<li>{e(i)}</li>" for i in d["specify"])}</ol></section><hr class="spl">'
            f'<section class="sec w">{top(ui["proof"], ui["proofH"])}<div class="hang">{"".join(frame(C, *s) for s in d["shots"])}</div></section><hr class="spl">'
            f'<section class="sec">{top(ui["questions"], C["wine"]["faq"]["h2"])}{faq_block(C, d["faq"])}</section><hr class="spl">'
            + kit(C, P, x["title"]) + talk_ml(C, P))
    return shell_ml(C, P, f'{P}{x["slug"]}/', x["meta"], body, extra_head=faq_ld(d["faq"]), cls=f'phys-{x["key"]}', sector=x["key"])


def ppwr_tool(C, x):
    """Upload form of the PPWR landing: posts the label's sheet PDF to the portal on Render and downloads the PPWR sheet (assets/ppwr.js)."""
    t = x.get("tool")
    if not t:
        return ""
    attrs = " ".join(f'data-{k}="{e(t[k])}"' for k in ("busy", "ok", "conn", "nofile", "big"))
    return (f'<section class="sec ppwr-tool" id="ppwr-tool"><span class="mi">{e(t["eyebrow"])}</span><h2 class="h2" style="margin:14px 0 22px;font-size:clamp(30px,3.8vw,60px);max-width:22ch">{e(t["h2"])}</h2><p class="lead">{e(t["lead"])}</p>'
            f'<form class="form" id="ppwr-form" data-endpoint="{e(t["endpoint"])}" data-lang="{"fr" if C["lang"] == "fr" else "it"}" {attrs} novalidate style="margin-top:34px;max-width:760px">'
            f'<label class="full">{e(t["pick"])}<input id="ppwr-file" name="scheda" type="file" accept="application/pdf,.pdf" required><small class="mi dim">{e(t["hint"])}</small></label>'
            f'<div class="full"><button class="cta pill" type="submit">{e(t["button"])} ↗</button></div>'
            f'<p class="form-msg mi" id="ppwr-msg" role="status" aria-live="polite" hidden></p></form>'
            f'<p class="mi dim" style="margin-top:26px;max-width:70ch">{e(t["note"])}</p></section><hr class="spl">'
            f'<script src="/assets/ppwr.js" defer></script>')


def landing_ml(C, P, x):
    ui = C["ui"]; sec = next(s for s in C["sectors"] if s["key"] == x["sector"])
    media = (f'<figure class="lmedia" data-light><img src="/assets/{e(x["macro"])}" alt="" loading="lazy" width="1400" height="1050" data-par></figure>'
             if x["macro"] else frame(C, x["shots"][0][0], x["shots"][0][1]))
    cta = (f'<a class="cta pill" href="{P}samples/">{e(ui["requestSamples"])} ↗</a><a class="cta pill ghost" href="{P}contact/?topic=quote">{e(ui["requestQuote"])} ↗</a>' if x["cta"] == "samples"
           else f'<a class="cta pill" href="{P}contact/?topic=quote">{e(ui["requestQuote"])} ↗</a><a class="cta pill ghost" href="{P}samples/">{e(ui["requestSamples"])} ↗</a>')
    col = lambda t, items: f'<div><span class="mi">{e(t)}</span><ul class="rows">{"".join(f"<li>{e(i)}</li>" for i in items)}</ul></div>'
    body = (f'<section class="lhero"><div class="say"><span class="mi">{e(x.get("eyebrow") or sec["title"])} / {e(ui["answer"])}</span><h1 class="h2">{e(x["h1"])}</h1><p class="lead">{e(x["lead"])}</p><div class="ctas">{cta}</div></div>'
            f'<div class="med">{media}</div><div class="motif" aria-hidden="true"></div></section><hr class="spl">'
            + ppwr_tool(C, x) +
            f'<section class="sec w"><div class="tri">{col(ui["capability"], x["cap"])}{col(ui["applications"], x["apps"])}{col(ui["materials"], x["mats"])}</div>'
            f'<div style="margin-top:clamp(34px,5vw,70px)"><span class="mi">{e(ui["technologies"])}</span>{tech_links(C, P, x["tech"])}</div></section><hr class="spl">'
            f'<section class="sec">{top(ui["questions"], C["wine"]["faq"]["h2"])}{faq_block(C, x["faq"])}</section><hr class="spl">'
            f'<section class="sec w">{top(ui["proof"], ui["proofH"])}<div class="hang pair">{"".join(frame(C, *s) for s in x["shots"])}</div>'
            f'<div style="margin-top:clamp(34px,5vw,70px)"><span class="mi">{e(ui["related"])}</span><div class="tl">{"".join(f"""<a class="cta" href="{P}{h}">{e(l)} →</a>""" for l, h in x["links"])}</div></div></section>'
            + talk_ml(C, P))
    return shell_ml(C, P, f'{P}{x["slug"]}/', x["meta"], body, extra_head=faq_ld(x["faq"]), cls=f'phys-{x["sector"]}', sector=x["sector"])


def phead(eyebrow, h1, lead="", mega=True):
    return f'<section class="phead"><span class="mi">{e(eyebrow)}</span><h1 class="{"mega" if mega else "h2"}">{e(h1)}</h1>{f"<p class=lead>{e(lead)}</p>" if lead else ""}</section>'


def tech_ml(C, P):
    t, h, ui = C["technologies"], C["home"], C["ui"]; tech = {i["id"]: i for i in t["items"]}; r = random.Random(4); out = ""
    datam = "".join(f'<b>N° {i:04d}</b> / LOT 000000 / SN {r.randrange(16**4):04X}-{r.randrange(16**4):04X} / ' for i in range(1, 90))
    for i, g in enumerate(h["lab"]["groups"]):
        media = (f'<figure class="lmedia" data-light><img src="/assets/{g[2]}" alt="{e(g[0])} macro" loading="lazy" width="1400" height="1050" data-par><figcaption class="mi">{e(h["lab"]["macro"])}</figcaption></figure>'
                 if g[2] else f'<figure class="lmedia"><div class="datam">{datam}</div><figcaption class="mi">{e(h["lab"]["data"])}</figcaption></figure>')
        rows = "".join(f'<div class="row" id="{k}"><strong>{e(tech[k]["title"])}</strong><span>{e(tech[k]["text"])}</span></div>' for k in g[1])
        out += (f'<section class="sec labsec{" w" if i % 2 else ""}"><div class="split{" r" if i % 2 else ""}"><div class="a">{media}</div>'
                f'<div class="b"><span class="mi">LAB / {i+1:02d}</span><h2 class="mega rv" style="font-size:clamp(46px,8vw,150px);margin:14px 0 26px">{e(g[0])}</h2><div class="lrows">{rows}</div></div></div></section><hr class="spl">')
    return shell_ml(C, P, f"{P}technologies/", t["meta"], phead(h["lab"]["eyebrow"], t["h1"], t["lead"]) + '<hr class="spl">' + out + talk_ml(C, P))


def work_ml(C, P):
    w, ui = C["work"], C["ui"]; s = w["showcase"]
    show = "".join(
        f'<figure class="rv"><div class="im" data-light><img src="/assets/{e(i["image"])}" alt="{e(i["title"])}" loading="lazy" width="720" height="900" data-par></div>'
        f'<figcaption><span class="mi">UP / {n+1:03d}</span><span class="t">{e(i["title"])}</span><span class="mi c">{e(" + ".join(i["finishes"]))}{" · " + e(i["badge"]) if i.get("badge") else ""}</span></figcaption></figure>'
        for n, i in enumerate(w["items"]))
    f = w["caseFields"]
    cases = "".join(
        f'<article class="split"><div class="a"><img src="/assets/{e(c["image"])}" alt="{e(c["title"])}" loading="lazy"></div><div class="b"><h3 class="h2">{e(c["title"])}</h3><dl class="facts">'
        + "".join(f"<dt>{e(f[k])}</dt><dd>{e(c[k])}</dd>" for k in ("challenge", "solution", "materials", "technologies", "result")) + "</dl></div></article>"
        for c in w["cases"]) or f'<p class="lead">{e(w["caseEmpty"])}</p>'
    body = (phead(ui["work"], w["h1"], w["lead"]) + f'<section class="sec w"><div class="show">{show}</div></section><hr class="spl">'
            f'<section class="sec" id="showcase">{top(s["tag"], s["h2"])}<div class="split"><div class="a"><figure class="lmedia" data-light><img src="/assets/{e(s["image"])}" alt="{e(s["title"])}" loading="lazy" width="720" height="900"></figure></div>'
            f'<div class="b"><h3 class="h2" style="font-size:clamp(28px,3.4vw,54px);margin-bottom:22px">{e(s["title"])}</h3><dl class="facts">{"".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in s["rows"])}</dl></div></div></section><hr class="spl">'
            f'<section class="sec w" id="case-studies">{top(ui["work"], w["caseH2"])}{cases}</section>' + talk_ml(C, P))
    return shell_ml(C, P, f"{P}work/", w["meta"], body)


def about_ml(C, P):
    p, h, ui = C["pages"]["about"], C["home"], C["ui"]; po = h["position"]
    def num(a):
        d = "".join(ch for ch in a if ch.isdigit())
        return f'<b data-count="{d}" data-suf="{e(a[len(d):])}">{e(a)}</b>' if a[:1].isdigit() else f"<b>{e(a)}</b>"
    body = (phead(ui["about"], p["h1"]) + f'<section class="sec w about"><p class="rv">{e(h["about"]["p1"])}</p><p class="rv">{e(h["about"]["p2"])}</p></section><hr class="spl">'
            f'<section class="sec">{top(ui["about"], p["factsH2"])}<dl class="facts wide">{"".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in p["facts"])}</dl></section><hr class="spl">'
            f'<section class="sec w"><div class="net"><h2 class="mega rv">{e(po["mega"])}</h2><div class="txt"><span class="mi">{e(po["chain"])}</span><p class="lead" style="color:var(--ink)">{e(po["h2"])}</p><p class="lead">{e(po["p"])}</p></div>{net_map(C)}</div></section><hr class="spl">'
            f'<section class="sec t"><div class="nums">{"".join(f"""<div>{num(a)}<span class="mi">{e(b)}</span></div>""" for a, b in h["numbers"])}</div></section>' + talk_ml(C, P))
    return shell_ml(C, P, f"{P}about/", p["meta"], body)


FILE_ACCEPT = ".pdf,.ai,.eps,.svg,.jpg,.jpeg,.png,.webp,.heic,.heif,.tif,.tiff,.zip,image/*,application/pdf"
HIDDEN = lambda extra=(): "".join(f'<input type="hidden" name="{n}">' for n in ("website", "lang", "timestamp", "source_page", "landing_page", "referrer", "utm_source", "utm_medium", "utm_campaign", "gclid") + tuple(extra))


def form_data(C, sent=None):
    """Attributes read by assets/lead.js: where to send, and the messages it shows."""
    s, ui = C["site"], C["ui"]
    return (f'data-endpoint="{e(FORM_ENDPOINT or s["formEndpoint"])}" data-email="{e(s["email"])}" data-none="{e(ui["formNotConnected"])}" data-sent="{e(sent or ui["formSent"])}" '
            f'data-error="{e(ui["formError"])}" data-mail="{e(ui["formMail"])}" data-big="{e(ui["fileTooBig"])}" data-sending="{e(ui["sending"])}"')


SHORT = {"samples": ("samples", "hintSamples"), "contact": ("specialist", "hintContact")}   # page -> request type saved, hint in the message field
COUNTRY_GUESS = {"it": "Italia", "fr": "France"}   # pre-filled country where the page language is a safe guess (German and English are not)


def direct_ml(C, s, ui):
    cards = "".join(f'<div class="office"><span class="mi">{e(r)}</span><strong>{e(n)}</strong><address>{"<br>".join(e(l) for l in ls)}</address></div>' for r, n, ls in office_cards(C))
    direct = (f'<div class="direct"><div class="offices">{cards}</div>'
              f'<div class="reach"><p><a href="mailto:{e(s["email"])}">{e(s["email"])}</a></p><p><a href="tel:{e(s["phone"].replace(" ", ""))}">{e(s["phone"])}</a></p></div>')
    if s.get("whatsapp"):
        direct += (f'<div class="wa"><strong>{e(ui["whatsappH"])}</strong><p class="lead">{e(ui["whatsappP"])}</p>'
                   f'<a class="wa-btn" href="{e(wa_url(C))}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20.5 3.5A11 11 0 0 0 2 18.6L1 23l4.6-1.2A11 11 0 1 0 20.5 3.5Zm-8.7 2a9 9 0 0 1 7.8 13.5l-.3.5-.8.2a9 9 0 0 1-8-1.3l-.5-.3-2.8.7.7-2.7-.3-.6a9 9 0 0 1 3.5-11Z"/></svg>WhatsApp</a></div>')
    return direct + '</div>'


def short_ml(C, P, key, p, f, s, ui, secs):
    """Short request form (samples, contact): name, email, message required; company and country optional; file behind a link.
    request_type is fixed by the page; sector is a hidden list that lead.js (?sector=) or form.js (sector page seen in this visit) fills, empty otherwise."""
    rtype, hint = SHORT[key]
    opt = lambda k: f'<span>{e(f[k])} <span class="opt">({e(f["optional"])})</span></span>'
    upload = (f'<p class="full attach"><button type="button" class="alink" data-attach aria-expanded="false" aria-controls="f-filebox">{e(f["attach"])}</button></p>'
              f'<label class="full" id="f-filebox" hidden>{e(f["file"])}<input id="f-file" name="file" type="file" accept="{FILE_ACCEPT}"><small class="mi dim">{e(f["fileHint"])}</small></label>'
              if (FORM_ENDPOINT or s["formEndpoint"]) else "")
    form = (f'<form class="form short" data-form data-short data-bad-email="{e(f["emailBad"])}" data-required="{e(f["required"])}" {form_data(C)}>'
            f'<label>{e(f["name"])}<input id="f-name" name="name" autocomplete="name" required></label>'
            f'<label>{e(f["email"])}<input id="f-email" name="email" type="email" autocomplete="email" inputmode="email" required aria-describedby="f-email-err"><small class="ferr" id="f-email-err" hidden></small></label>'
            f'<label class="full">{e(f["message"])}<textarea id="f-message" name="message" required placeholder="{e(f[hint])}"></textarea></label>{upload}'
            f'<label>{opt("company")}<input id="f-company" name="company" autocomplete="organization"></label>'
            f'<label>{opt("country")}<input id="f-country" name="country" autocomplete="country-name" value="{e(COUNTRY_GUESS.get(C["lang"], ""))}"></label>'
            f'<select name="sector" hidden tabindex="-1" aria-hidden="true"><option value="" data-en=""></option>{secs}</select>'
            f'<input type="hidden" name="request_type" value="{rtype}">{HIDDEN()}'
            f'<div class="full"><button class="cta pill" type="submit">{e(ui["send"])} ↗</button></div><p class="form-msg mi" hidden></p></form>')
    return shell_ml(C, P, f"{P}{key}/", p["meta"], phead(ui["contact"], p["h1"], p["lead"], mega=False) + f'<hr class="spl"><section class="sec w"><div class="split"><div class="a">{form}</div><div class="b">{direct_ml(C, s, ui)}</div></div></section>')


def form_ml(C, P, key, topic):
    """Request form. Besides the visible fields it records timestamp, source page, landing page, referrer and UTM values (assets/lead.js)."""
    p, f, s, ui = C["pages"][key], C["form"], C["site"], C["ui"]
    opts = "".join(f'<option value="{k}"{" selected" if k == topic else ""}>{e(v)}</option>' for k, v in f["topics"].items())
    en = {x["key"]: x["title"] for x in json.loads(rd(f"content/{DEFAULT}.json"))["sectors"]}   # the dataLayer gets the English name in every language
    secs = "".join(f"<option value=\"{x['key']}\" data-en=\"{e(en.get(x['key'], x['title']))}\">{e(x['title'])}</option>" for x in C["sectors"]) + f"<option value=\"other\" data-en=\"Other\">{e(ui['other'])}</option>"
    if key in SHORT:   # samples and contact: three required fields; request type set by the page, sector by the visit (assets/form.js)
        return short_ml(C, P, key, p, f, s, ui, secs)
    hidden = HIDDEN()
    upload = (f'<label class="full">{e(f["file"])}<input id="f-file" name="file" type="file" accept="{FILE_ACCEPT}"><small class="mi dim">{e(f["fileHint"])}</small></label>' if (FORM_ENDPOINT or s["formEndpoint"]) else "")
    form = (f'<form class="form" data-form {form_data(C)}>'
            f'<label>{e(f["name"])}<input id="f-name" name="name" autocomplete="name" required></label><label>{e(f["company"])}<input id="f-company" name="company" autocomplete="organization" required></label>'
            f'<label>{e(f["country"])}<input id="f-country" name="country" autocomplete="country-name" required></label><label>{e(f["email"])}<input id="f-email" name="email" type="email" autocomplete="email" required></label>'
            f'<label>{e(f["sector"])}<select id="f-sector" name="sector">{secs}</select></label><label>{e(f["topic"])}<select id="f-topic" name="request_type">{opts}</select></label>'
            f'<label class="full">{e(f["message"])}<textarea id="f-message" name="message" required></textarea></label>{upload}{hidden}'
            f'<div class="full"><button class="cta pill" type="submit">{e(ui["send"])} ↗</button></div><p class="form-msg mi" hidden></p></form>')
    cards = "".join(f'<div class="office"><span class="mi">{e(r)}</span><strong>{e(n)}</strong><address>{"<br>".join(e(l) for l in ls)}</address></div>' for r, n, ls in office_cards(C))
    direct = (f'<div class="direct"><div class="offices">{cards}</div>'
              f'<div class="reach"><p><a href="mailto:{e(s["email"])}">{e(s["email"])}</a></p><p><a href="tel:{e(s["phone"].replace(" ", ""))}">{e(s["phone"])}</a></p></div>')
    if s.get("whatsapp"):
        direct += (f'<div class="wa"><strong>{e(ui["whatsappH"])}</strong><p class="lead">{e(ui["whatsappP"])}</p>'
                   f'<a class="wa-btn" href="{e(wa_url(C))}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20.5 3.5A11 11 0 0 0 2 18.6L1 23l4.6-1.2A11 11 0 1 0 20.5 3.5Zm-8.7 2a9 9 0 0 1 7.8 13.5l-.3.5-.8.2a9 9 0 0 1-8-1.3l-.5-.3-2.8.7.7-2.7-.3-.6a9 9 0 0 1 3.5-11Z"/></svg>WhatsApp</a></div>')
    direct += '</div>'
    return shell_ml(C, P, f"{P}{key}/", p["meta"], phead(ui["contact"], p["h1"], p["lead"], mega=False) + f'<hr class="spl"><section class="sec w"><div class="split"><div class="a">{form}</div><div class="b">{direct}</div></div></section>')


def quote_ml(C, P):
    """Instant indicative price: photo or file of the label + quantity. Reading and pricing happen on the server (/api/quote/*)."""
    p, s, ui = C["pages"]["quote"], C["site"], C["ui"]; t = p["t"]
    mats = "".join(f'<option value="{k}">{e(t["m_" + k])}</option>' for k in ("coated", "wine", "textured", "pp_white", "pp_clear"))
    chk = lambda k: f'<label class="qc"><input type="checkbox" id="q-{k}"><span>{e(t[k])}</span></label>'
    chips = "".join(f'<button type="button" class="mi" data-q="{q}"></button>' for q in (1000, 5000, 10000, 25000))
    tel = f'<a class="cta" href="tel:{e(s["phone"].replace(" ", ""))}">{e(t["call"])} {e(s["phone"])} →</a>' if s["phone"] else ""
    demo = (f'<div class="qdemo" aria-hidden="true"><svg viewBox="0 0 400 300" preserveAspectRatio="xMidYMid meet"><defs><linearGradient id="qmet" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8d9498"/><stop offset=".45" stop-color="#eef0f1"/><stop offset=".6" stop-color="#a7adb0"/><stop offset="1" stop-color="#5f666a"/></linearGradient></defs>'
            '<rect class="lb" x="135" y="42" width="130" height="216" rx="3"/><circle class="fo" cx="200" cy="104" r="26"/><circle class="fo i" cx="200" cy="104" r="17"/>'
            '<path class="tx" d="M160 156h80M170 170h60M150 206h100M150 216h100M150 226h64"/><path class="em" d="M158 186h84"/>'
            '<path class="dm" pathLength="1" d="M135 272h130M135 267v10M265 267v10M290 42v216M285 42h10M285 258h10"/>'
            '<path class="ld l2" pathLength="1" d="M135 150H92"/><path class="ld l3" pathLength="1" d="M226 104h66"/><path class="ld l4" pathLength="1" d="M242 186h50"/></svg>'
            f'<span class="tag t1 mi">80 × 130 mm</span><span class="tag t2 mi">{e(t["m_wine"])}</span><span class="tag t3 mi">{e(t["foil"])}</span><span class="tag t4 mi">{e(t["relief"])}</span><i class="beam"></i></div>')
    f = C["form"]
    if FORM_ENDPOINT or s["formEndpoint"]:   # the file already chosen above leaves with the request: nothing to upload twice
        request = (f'<form class="form qreq" id="q-req" data-form data-here {form_data(C, t["rq_sent"])}>'
                   f'<div class="full qreq-h"><span class="mi">{e(t["rq_h"])}</span><p>{e(t["rq_p"])}</p></div>'
                   f'<label>{e(f["name"])}<input name="name" autocomplete="name" required></label><label>{e(f["company"])}<input name="company" autocomplete="organization" required></label>'
                   f'<label>{e(f["email"])}<input name="email" type="email" autocomplete="email" required></label><label>{e(f["country"])}<input name="country" autocomplete="country-name"></label>'
                   f'<label class="full">{e(t["rq_notes"])}<textarea name="message" placeholder="{e(t["rq_ph"])}"></textarea></label>'
                   f'<input type="hidden" name="request_type" value="quote">{HIDDEN()}'
                   f'<div class="full ctas"><button class="cta pill" type="submit">{e(t["rq_send"])} ↗</button>{tel}</div><p class="form-msg mi" hidden></p></form>')
    else:
        request = f'<div class="ctas"><a class="cta pill" id="q-cta" href="{P}contact/?topic=quote">{e(t["cta"])} ↗</a>{tel}</div>'
    scan = "".join(f'<li class="mi"><i class="dot"></i>{e(t[k])}<b></b></li>' for k in ("scan1", "scan2", "scan3"))
    head = (f'<section class="phead qhero"><span class="mi">{e(p["eyebrow"])}</span><h1 class="mega rv">{e(p["h1a"])} <span>{e(p["h1b"])}</span></h1>'
            f'<p class="lead">{e(p["lead"])}</p></section>')
    body = (head + f"""<hr class="spl"><section class="sec w quote" id="quote" data-contact="{P}contact/" data-lang="{C["lang"]}" data-api="{e(QUOTE_API or s.get("quoteApi", ""))}">
<div class="split"><div class="a">
  <span class="mi">{e(t["s1"])}</span>
  <div class="qdrop" id="q-drop">
    <div class="qpick" id="q-pick">{demo}<p class="qdemo-cap">{e(t["demo"])}</p><div class="qbtns"><button class="cta pill only-touch" type="button" id="q-bphoto">{e(t["photo"])} ↗</button><button class="cta pill ghost" type="button" id="q-bfile">{e(t["file"])} ↗</button></div><p class="mi dim only-mouse">{e(t["drop"])}</p></div>
    <figure class="qprev" id="q-prev" hidden><div class="qshot"><img id="q-img" alt=""><i class="beam"></i><i class="cn a"></i><i class="cn b"></i><i class="cn c"></i><i class="cn d"></i><span class="qdim mi" id="q-dim" hidden></span></div><figcaption><button class="cta" type="button" id="q-again">{e(t["again"])} →</button></figcaption></figure>
  </div>
  <p class="mi dim qhint">{e(t["hint"])}</p>
  <input type="file" id="q-photo" accept="image/*" capture="environment" hidden><input type="file" id="q-file" accept="image/*,application/pdf" hidden>
</div><div class="b">
  <div class="qstate" id="q-reading" hidden><span class="mi">{e(t["reading"])}</span><ul>{scan}</ul></div>
  <div id="q-form" hidden>
    <span class="mi">{e(t["s2"])}</span><p class="qsub" id="q-sub">{e(t["fix"])}</p>
    <div class="form qf">
      <label>{e(t["w"])}<input id="q-w" inputmode="numeric" autocomplete="off"></label><label>{e(t["h"])}<input id="q-h" inputmode="numeric" autocomplete="off"></label>
      <p class="mi dim full" id="q-sizenote"></p>
      <label class="full">{e(t["mat"])}<select id="q-mat">{mats}</select></label>
      <div class="full qchecks">{chk("varnish")}{chk("foil")}{chk("foil2")}{chk("relief")}</div>
    </div>
    <span class="mi qs3">{e(t["s3"])}</span>
    <div class="form qf"><label class="full">{e(t["qty"])}<input id="q-qty" inputmode="numeric" autocomplete="off" placeholder="5000"></label>
      <div class="full qchips" id="q-chips">{chips}</div></div>
    <p class="form-msg mi" id="q-err" hidden></p>
    <div class="qprice" id="q-price" hidden aria-live="polite">
      <span class="mi">{e(t["from"])}</span>
      <p class="qbig"><b id="q-total"></b><i class="qline"></i><span class="mi">{e(t["vat"])}</span></p>
      <p class="mi" id="q-per"></p>
      <p class="qcfg"><span class="mi">{e(t["for"])}</span> <span id="q-cfg"></span></p>
      <div class="qtab"><span class="mi">{e(t["others"])}</span><dl class="facts" id="q-table"></dl></div>
      <p class="qnote">{e(t["note"])}</p>
      {request}
    </div>
  </div>
</div></div></section>""")
    foot = '<script type="application/json" id="q-t">' + json.dumps(t, ensure_ascii=False).replace("</", "<\\/") + '</script><script src="/assets/quote.js" defer></script>'
    return shell_ml(C, P, f"{P}quote/", p["meta"], body, extra_head='<link rel="stylesheet" href="/assets/quote.css">', extra_foot=foot)


def sustain_ml(C, P):
    s, ui = C["sustainability"], C["ui"]
    flow = '<div class="mflow">' + "".join(f'<span class="mi">{e(x)}</span>' + ('<i></i>' if i < 3 else "") for i, x in enumerate(s["flow"])) + "</div>"
    sec = lambda n, h, inner, w=False: f'<section class="sec{" w" if w else ""}"><header class="top"><span class="mi">{n:02d} / {len(s["flow"]) + 3:02d}</span><h2 class="h2 rv">{e(h)}</h2></header>{inner}</section><hr class="spl">'
    rows = lambda items: '<div class="lrows">' + "".join(f'<div class="row"><strong>{e(a)}</strong><span>{e(b)}</span></div>' for a, b in items) + "</div>"
    a, b, c, d, f, g, r = (s[k] for k in ("s1", "s2", "s3", "s4", "s5", "s6", "s7"))
    stack = '<div class="stack" aria-hidden="true">' + "".join(f'<div class="ly ly{i}" style="--i:{i}"><span class="mi">{e(x)}</span></div>' for i, x in enumerate(d["layers"])) + "</div>"
    body = (f'<section class="phead"><span class="mi">{e(s["eyebrow"])}</span><h1 class="mega">{e(s["h1a"])} <span style="display:block;color:var(--tgl)">{e(s["h1b"])}</span></h1><p class="lead">{e(s["intro"])}</p>{flow}</section><hr class="spl">'
            + sec(1, a["h"], f'<div class="split"><div class="a"><p class="lead" style="margin-bottom:30px">{e(a["p"])}</p>{rows(a["rows"])}</div><div class="b"><figure class="lmedia" data-light><img src="/assets/{e(a["img"])}" alt="Paper fibre, macro" loading="lazy" data-par></figure></div></div>', True)
            + sec(2, b["h"], f'<p class="lead" style="color:var(--ink);max-width:54ch;font-size:clamp(20px,2.2vw,30px)">{e(b["p"])}</p><p class="mi" style="margin-top:22px">{e(b["note"])}</p>')
            + sec(3, c["h"], rows(c["rows"]), True)
            + sec(4, d["h"], f'<div class="split"><div class="a">{stack}</div><div class="b"><p class="lead" style="color:var(--ink);margin-bottom:18px">{e(d["p"])}</p><p class="lead">{e(d["p2"])}</p></div></div>')
            + sec(5, f["h"], f'<div class="mflow big">{"".join(f"""<span>{e(x)}</span>""" + ("<i></i>" if i < 2 else "") for i, x in enumerate(f["steps"]))}</div><p class="lead" style="margin-top:34px;max-width:60ch">{e(f["p"])}</p>', True)
            + sec(6, g["h"], f'<div class="net"><div class="txt"><span class="mi">{e(g["place"])}</span><p class="lead" style="color:var(--ink)">{e(g["p"])}</p></div>{net_map(C)}</div>')
            + f'<section class="sec w"><header class="top"><span class="mi">07 / 07 — {e(r["eyebrow"])}</span><h2 class="h2 rv">{e(r["h"])}</h2><p class="lead">{e(r["p"])}</p></header>'
              f'<div class="split"><div class="a"><span class="mi"><i class="dot"></i>{e(r["todayH"])}</span><ul class="rows" style="margin-top:14px">{"".join(f"<li>{e(x)}</li>" for x in r["today"])}</ul></div>'
              f'<div class="b"><span class="mi">{e(r["nextH"])}</span><div class="lrows" style="margin-top:14px">{"".join(f"""<div class="row"><strong>{e(x)}</strong><span class="mi st">{e(y)}</span></div>""" for x, y in r["next"])}</div></div></div></section>'
            + talk_ml(C, P))
    return shell_ml(C, P, f"{P}sustainability/", s["meta"], body)


def blog_sitemap(B, loc, site):
    if not B:
        return ""
    out = ""
    latest = max(p["updated"] for p in B["posts"])
    for r, ls, d in [("/blog/", blog_langs(B), latest)] + [(f"/blog/{p['slug']}/", blog_langs(B, p["slug"]), p["updated"]) for p in B["posts"]]:
        lm = f"<lastmod>{d}</lastmod>"
        for l in ls:
            if loc(l, r).startswith(site + "/"):
                alt = "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{loc(a, r)}"/>' for a in ls) if len(ls) > 1 else ""
                out += f"  <url><loc>{loc(l, r)}</loc>{lm}{alt}</url>\n"
    return out


LLMS_LOCAL = {   # short llms.txt in the language of a country domain (only addresses of that domain)
    "fr": {"intro": "{legal} (TVA {vat}), fondée en {founded}, conçoit, imprime et façonne des étiquettes adhésives à Trieste (Italie) pour des marques, domaines viticoles, fabricants, agents et distributeurs en France et dans toute l'Europe. Ce site présente UltraPixel en français ; les autres langues (italien, anglais, allemand) sont sur https://ultrapixel.it/.",
           "studio": "UltraPixel Studio : décrivez le produit et voyez trois propositions d'étiquette sur votre contenant", "design": "Création d'étiquettes",
           "facts": "Informations sur l'entreprise", "email": "E-mail", "phone": "Téléphone", "sectors": "Secteurs", "types": "Types d'étiquettes et applications",
           "tools": "Outils", "guides": "Guides pour les acheteurs d'étiquettes", "tech": "Technologies", "allTech": "Toutes les technologies", "contactH": "Contact et demandes",
           "contact": "Contact et demande de devis", "samples": "Demander des échantillons", "quote": "Prix indicatif d'une étiquette", "partners": "Agents et distributeurs",
           "about": "À propos", "aboutL": "À propos d'UltraPixel", "work": "Réalisations", "sustain": "Durabilité"},
}


def llms_local(C0, B, TL, t):
    """llms.txt of a country domain: written in its language, every address on this domain and final (no redirect)."""
    s = C0["site"]; l = C0["lang"]; u = lambda rel: pub(C0, l, rel); link = lambda title, rel, note="": f"- [{title}]({u(rel)})" + (f": {note}" if note else "")
    out = [f"# {s['name']}", "", f"> {s['description']}", "",
           t["intro"].format(legal=s["legalName"], vat=s["vatID"], founded=s["founded"]), ""]
    if TL and "labelDesign" in TL and l in TL["labelDesign"]:
        out += [link(t["design"], "/" + TL["labelDesign"]["slug"] + "/"), f"- [{t['studio']}]({TL['labelDesign']['studio']}/{l}/)", ""]
    out += [f"## {t['facts']}", "", *[f"- {n}: {a}" for n, a in offices(C0)]]
    if s["email"]: out.append(f"- {t['email']}: {s['email']}")
    if s["phone"]: out.append(f"- {t['phone']}: {s['phone']}")
    out += ["", f"## {t['sectors']}", "", *[link(x["meta"]["title"].split(" | ")[0], f"/{x['slug']}/", x["copy"]) for x in C0["sectors"]], "",
            f"## {t['types']}", "", *[link(x["h1"], f"/{x['slug']}/") for x in C0["landings"]], ""]
    if TL and l in TL.get("rollCalc", {}):
        out += [f"## {t['tools']}", "", link(TL["rollCalc"][l]["h1"], "/" + TL["rollCalc"]["slug"] + "/", TL["rollCalc"][l]["description"]), ""]
    if B:
        out += [f"## {t['guides']}", "", *[link(p[l]["h1"], f"/blog/{p['slug']}/", p[l]["description"]) for p in B["posts"] if l in p], ""]
    out += [f"## {t['tech']}", "", ", ".join(x["title"] for x in C0["technologies"]["items"]) + ".", "", link(t["allTech"], "/technologies/"), "",
            f"## {t['contactH']}", "", link(t["contact"], "/contact/"), link(t["samples"], "/samples/"), link(t["quote"], "/quote/"), link(t["partners"], "/partners/"), "",
            f"## {t['about']}", "", link(t["aboutL"], "/about/"), link(t["work"], "/work/"), link(t["sustain"], "/sustainability/"), ""]
    return "\n".join(out)


def llms_txt(C0, CE, B=None, TL=None):
    """/llms.txt: a short plain-text profile of UltraPixel for AI assistants (llmstxt.org), with links to the key pages.
    Written in English from the site's own copy; links point to the root language of this domain and to English."""
    if elsewhere(DEFAULT) and C0["lang"] in LLMS_LOCAL:   # country domain (ultrapixel.fr): its own short llms.txt, in French
        return llms_local(C0, B, TL, LLMS_LOCAL[C0["lang"]])
    s = CE["site"]; L = [C0["lang"]] + ([DEFAULT] if C0["lang"] != DEFAULT else [])
    u = lambda l, rel: pub(C0, l, rel)
    link = lambda title, rel, note="": "- " + " / ".join(f"[{title}{'' if i == 0 else ' (' + LANG_NAMES[l] + ')'}]({u(l, rel)})" for i, l in enumerate(L)) + (f": {note}" if note else "")
    offices = [f"- {n}: {a}" for n, a in [(s["legalName"], s["address"])] + [(x["name"], x["address"]) for x in s.get("offices", [])]]
    out = [f"# {s['name']}", "", f"> {s['description']}", "",
           f"{s['legalName']} (VAT {s['vatID']}) was founded in {s['founded']}. It designs, prints and finishes self-adhesive labels in Trieste, Italy, "
           "for brands, wineries, manufacturers, agents and distributors in Italy and across Europe.", "",
           *([TL["labelDesign"]["en"]["llms"], "", link("Label design service", "/" + TL["labelDesign"]["slug"] + "/"), *[f"- [UltraPixel Studio ({LANG_NAMES[x]})]({TL['labelDesign']['studio']}/{x}/): describe the product and see three label proposals on your container" for x in L], ""] if TL and "labelDesign" in TL else []),
           "## Company facts", "", *offices]
    if s["email"]: out.append(f"- Email: {s['email']}")
    if s["phone"]: out.append(f"- Phone: {s['phone']}")
    out += [f"- Website languages: {', '.join(LANG_NAMES[l] for l in LANGS if not elsewhere(l))}" + "".join(f"; {LANG_NAMES[l]} on {PUB[l]}/" for l in LANGS if elsewhere(l)), "",
            "## Sectors", "", *[link(x["title"] + " labels", f"/{x['slug']}/", x["copy"]) for x in CE["sectors"]], "",
            "## Label types and applications", "", *[link(x["h1"], f"/{x['slug']}/") for x in CE["landings"]], "",
            *(["## Tools", "", "- [" + TL["rollCalc"]["en"]["h1"] + "](" + u(DEFAULT, "/" + TL["rollCalc"]["slug"] + "/") + "): " + TL["rollCalc"]["en"]["description"], ""] if TL else []),
            *(["## Guides for label buyers", "", *["- " + " / ".join(f"[{p[l]['h1']}]({u(l, '/blog/' + p['slug'] + '/')})" for l in [x for x in LANGS if x in p] if l in L or l == DEFAULT) + f": {p[DEFAULT]['description']}" for p in B["posts"] if DEFAULT in p], ""] if B else []),
            "## Technologies", "", ", ".join(t["title"] for t in CE["technologies"]["items"]) + ".", "", link("All technologies", "/technologies/"), "",
            "## Contact and requests", "", link("Contact and quote requests", "/contact/"), link("Request samples", "/samples/"),
            link("Indicative label price", "/quote/"), link("Agents and distributors", "/partners/"), "",
            "## About", "", link("About UltraPixel", "/about/"), link("Work", "/work/"), link("Sustainability", "/sustainability/"), ""]
    return "\n".join(out)


def legal_ml(C, P, key):
    d = C["legal"][key]
    if key == "cookies" and not tracking(C):   # no Tag Manager on this site (ultrapixel.fr): the cookie-free policy
        d = C["legal"]["cookiesBasic"]
    if key == "privacy" and tracking(C) and C["legal"].get("privacyTracking"):
        x = C["legal"]["privacyTracking"]; secs = list(d["sections"])
        i = next((n + 1 for n, (h, _) in enumerate(secs) if h == x["after"]), len(secs))
        d = dict(d, sections=secs[:i] + list(x["sections"]) + secs[i:])
    body = (phead(C["site"]["termsVersion" if key == "terms" else "privacyVersion"], d["h1"], mega=False) + '<hr class="spl"><section class="sec w"><div class="legal-text">'
            + "".join(f"<h2>{e(a)}</h2><p>{e(b)}</p>" for a, b in d["sections"]) + "</div></section>")
    return shell_ml(C, P, f"{P}{key}/", d["meta"], body)


# ---------------------------------------------------------------- blog (content/blog.json)
# Each article is written per language (not through the i18n string map): an article is published only in the
# languages it has, with hreflang between those, and the language switcher sends the other languages to their homepage.
BLOG_CSS = ('<style>.post{max-width:76ch}.post>p,.post li{color:var(--gra);font-size:clamp(16px,1.15vw,18px);line-height:1.62}.post>p{margin:0 0 18px}'
            '.post h2{font-size:clamp(26px,2.7vw,40px);line-height:1.08;margin:clamp(48px,6vw,80px) 0 18px}.post ul,.post ol{margin:0 0 20px;padding-left:1.2em;display:grid;gap:8px}'
            '.post strong{color:var(--ink);font-weight:600}.post a{color:var(--ink);text-decoration:underline;text-underline-offset:3px}'
            '.ans{background:var(--white);border:1px solid var(--hair);border-left:3px solid var(--ink);padding:clamp(20px,2.4vw,30px);margin:0 0 30px}'
            '.ans p{margin:10px 0 0;color:var(--ink);font-size:clamp(17px,1.4vw,21px);line-height:1.5}.keys{border-top:1px solid var(--hair);padding-top:20px;margin-bottom:10px}'
            '.keys ul{margin-top:12px}.tw{overflow-x:auto;margin:6px 0 24px;border-top:1px solid var(--ink)}.tw table{border-collapse:collapse;width:100%;min-width:560px;font-size:15px;line-height:1.45}'
            '.tw th{font:400 11px/1.3 var(--mono);letter-spacing:.12em;text-transform:uppercase;text-align:left;color:var(--gra);padding:12px 14px 12px 0;border-bottom:1px solid var(--hair)}'
            '.tw td{vertical-align:top;padding:12px 14px 12px 0;border-bottom:1px solid var(--hair);color:var(--gra)}.tw td:first-child{color:var(--ink);font-weight:500}'
            '.pmeta{display:flex;flex-wrap:wrap;gap:6px 18px}.src{margin-top:clamp(40px,5vw,70px);border-top:1px solid var(--hair);padding-top:20px}.src ol{margin-top:12px;font-size:15px}'
            '.blist{display:grid;max-width:1100px}.blist a{display:grid;grid-template-columns:minmax(0,150px) 1fr;gap:6px 30px;padding:clamp(22px,3vw,36px) 0;border-top:1px solid var(--hair);color:inherit;text-decoration:none}'
            '.blist h2{font-size:clamp(24px,2.6vw,38px);line-height:1.08;margin-bottom:10px}.blist p{color:var(--gra);max-width:62ch;margin:0 0 14px}.blist a:hover h2{text-decoration:underline;text-underline-offset:4px}'
            '@media(max-width:700px){.blist a{grid-template-columns:1fr}}</style>')


def md(s, P):
    """Inline text: **bold** and [text](/path/ or https://…); everything else is escaped."""
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(s))
    def a(m):
        t, h = m.group(1), m.group(2)
        if h.startswith("/"):
            return f'<a href="{P}{h[1:]}">{t}</a>'
        return f'<a href="{h}" target="_blank" rel="noopener">{t}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", a, s)


def blog_date(d, lang):
    y, m, dd = d.split("-")
    months = {"en": "January February March April May June July August September October November December",
              "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
              "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
              "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember"}[lang].split()
    return f"{months[int(m) - 1]} {int(dd)}, {y}" if lang == "en" else f"{int(dd)}{'.' if lang == 'de' else ''} {months[int(m) - 1]} {y}"


def blog_langs(B, slug=None):
    if slug is None:
        return [l for l in LANGS if l in B["ui"] and any(l in p for p in B["posts"])]
    return [l for l in LANGS if l in next(p for p in B["posts"] if p["slug"] == slug)]


def blog_words(a):
    t = " ".join([a["answer"], *a["takeaways"]] + [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for s in a["sections"] for x in s["blocks"]])
    return len(t.split())


def blog_index(C, P, B):
    l = C["lang"]; u = B["ui"][l]; base = C["site"]["url"].rstrip("/"); langs = blog_langs(B)
    posts = [p for p in sorted(B["posts"], key=lambda p: p["date"], reverse=True) if l in p]
    items = "".join(f'<a href="{P}blog/{p["slug"]}/"><span class="mi">{e(blog_date(p["updated"], l))}<br>{e(p[l]["kicker"])}</span><div><h2>{e(p[l]["h1"])}</h2><p>{e(p[l]["description"])}</p><span class="cta">{e(u["read"])} →</span></div></a>' for p in posts)
    ld = {"@context": "https://schema.org", "@type": "Blog", "@id": pub(C, l, "/blog/") + "#blog", "name": u["h1"], "description": u["description"], "inLanguage": l,
          "url": pub(C, l, "/blog/"), "publisher": {"@id": base + "/#organization"},
          "blogPost": [{"@type": "BlogPosting", "headline": p[l]["h1"], "url": pub(C, l, f'/blog/{p["slug"]}/'), "datePublished": p["date"], "dateModified": p["updated"]} for p in posts]}
    tool = (f'<a href="{P}{C["calc"][1]}/"><span class="mi">{e(B["ui"][l].get("toolTag", "Tool"))}</span><div><h2>{e(C["calc"][0])}</h2><p>{e(C["calc"][2])}</p><span class="cta">{e(u["read"])} →</span></div></a>') if C.get("calc") else ""
    body = (phead(u["eyebrow"], u["h1"], u["lead"], mega=False) + f'<hr class="spl"><section class="sec w"><div class="blist">{tool}{items}</div></section>' + talk_ml(C, P))
    return shell_ml(C, P, f"{P}blog/", {"title": u["title"], "description": u["description"]}, body,
                    extra_head=BLOG_CSS + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>', langs=langs)


def blog_post(C, P, B, p):
    l = C["lang"]; u = B["ui"][l]; a = p[l]; base = C["site"]["url"].rstrip("/"); rel = f'/blog/{p["slug"]}/'
    out = ""
    for s in a["sections"]:
        out += f'<h2 id="{e(s.get("id", ""))}">{md(s["h"], P)}</h2>' if s.get("id") else f'<h2>{md(s["h"], P)}</h2>'
        for b in s["blocks"]:
            if isinstance(b, str):
                out += f"<p>{md(b, P)}</p>"
            elif "ul" in b or "ol" in b:
                t = "ul" if "ul" in b else "ol"; out += f"<{t}>" + "".join(f"<li>{md(i, P)}</li>" for i in b[t]) + f"</{t}>"
            elif "table" in b:
                tb = b["table"]
                out += ('<div class="tw"><table>' + (f'<caption class="mi" style="text-align:left;padding:10px 0">{e(tb["caption"])}</caption>' if tb.get("caption") else "")
                        + "<thead><tr>" + "".join(f'<th scope="col">{e(h)}</th>' for h in tb["head"]) + "</tr></thead><tbody>"
                        + "".join("<tr>" + "".join(f"<td>{md(c, P)}</td>" for c in r) + "</tr>" for r in tb["rows"]) + "</tbody></table></div>")
    mins = max(2, round(blog_words(a) / 220))
    au = p.get("author")   # optional named author: {"name": ..., "role": {lang: ...}}
    role = (au["role"].get(l) or au["role"].get("en", "")) if au else ""
    by = f'{au["name"]}, {role}' if au and role else (au["name"] if au else u["by"])
    when = f'{e(u["published"])} {e(blog_date(p["date"], l))}' + (f' · {e(u["updated"])} {e(blog_date(p["updated"], l))}' if p["updated"] != p["date"] else "")
    head = (f'<section class="phead"><span class="mi"><a href="{P}blog/" style="color:inherit">{e(u["eyebrow"])}</a> / {e(a["kicker"])}</span><h1 class="h2">{e(a["h1"])}</h1>'
            f'<div class="pmeta"><span class="mi">{when}</span><span class="mi">{e(by)}</span><span class="mi">{mins} {e(u["min"])}</span></div></section>')
    srcs = (f'<div class="src"><span class="mi">{e(u["sources"])}</span><ol>' + "".join(f'<li><a href="{e(h)}" target="_blank" rel="noopener">{e(t)}</a></li>' for t, h in a["sources"]) + "</ol>"
            + (f'<p class="mi dim" style="margin-top:14px">{e(u["notLegal"])}</p>' if p.get("legal") else "") + "</div>") if a.get("sources") else ""
    related = list(a["related"])
    if C.get("calc") and p["slug"] in CALC_POSTS:
        related = [(C["calc"][0], "/" + C["calc"][1] + "/")] + related[:3]
    rel_links = '<div class="tl">' + "".join(f'<a class="cta" href="{P}{h.lstrip("/")}">{e(t)} →</a>' for t, h in related) + "</div>"
    body = (head + '<hr class="spl"><section class="sec w"><article class="post">'
            f'<div class="ans"><span class="mi">{e(u["short"])}</span><p>{md(a["answer"], P)}</p></div>'
            f'<div class="keys"><span class="mi">{e(u["keys"])}</span><ul>' + "".join(f"<li>{md(k, P)}</li>" for k in a["takeaways"]) + "</ul></div>"
            + out + f'<h2>{e(u["faq"])}</h2>' + faq_block(C, a["faq"]) + srcs + "</article>"
            f'<div style="margin-top:clamp(40px,5vw,70px)"><span class="mi">{e(C["ui"]["related"])}</span>{rel_links}</div></section><hr class="spl">'
            + kit(C, P) + talk_ml(C, P))
    url = pub(C, l, rel)
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "@id": url + "#article", "headline": a["h1"], "description": a["description"], "inLanguage": l,
          "datePublished": p["date"], "dateModified": p["updated"], "mainEntityOfPage": url, "url": url, "image": base + "/assets/" + p.get("image", "macro-1.webp"),
          "author": ({"@type": "Person", "name": au["name"], "jobTitle": role, "worksFor": {"@id": base + "/#organization"}} if au else {"@id": base + "/#organization"}), "publisher": {"@id": base + "/#organization"}, "isPartOf": {"@id": pub(C, l, "/blog/") + "#blog"},
          "about": a["about"], "keywords": ", ".join(a["keywords"]), "wordCount": blog_words(a)}
    if a.get("sources"):
        ld["citation"] = [h for _, h in a["sources"]]
    return shell_ml(C, P, f"{P}blog/{p['slug']}/", {"title": a["title"], "description": a["description"]}, body,
                    extra_head=BLOG_CSS + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' + faq_ld(a["faq"]), langs=blog_langs(B, p["slug"]))


# ---------------------------------------------------------------- tools (content/tools.json): label roll calculator
CALC_CSS = ('<style>'
 '.rhero .mega{font-size:clamp(38px,8.4vw,150px)}.rhero .mega span{display:block;color:var(--tgl)}'
 '.rc{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:clamp(28px,4vw,64px);align-items:start;max-width:1240px}'
 '.rc .mi{display:block}'
 '.rstage{position:relative;margin-top:18px;border:1px solid transparent;'
 'background:linear-gradient(var(--white),var(--white)) padding-box,linear-gradient(90deg,var(--hair) 0 30%,#22B8D6 38%,#6F5BE8 46%,#D9438F 54%,#EBA43A 62%,var(--hair) 70% 100%) 0 0/300% 100% border-box;animation:redge 9s linear infinite}'
 '@keyframes redge{to{background-position:0 0,300% 0}}'
 '.rstage svg{display:block;width:100%;height:auto;overflow:visible}'
 '.rstage .ring{fill:none;stroke:var(--tg);stroke-width:.7;transition:r .7s cubic-bezier(.2,.7,.1,1)}'
 '.rstage .rout{fill:none;stroke:var(--ink);stroke-width:1.4;transition:r .7s cubic-bezier(.2,.7,.1,1)}'
 '.rstage .rcore{fill:var(--sheet);stroke:var(--ink);stroke-width:1.2;transition:r .7s cubic-bezier(.2,.7,.1,1)}'
 '.rstage .web{fill:var(--sheet);stroke:var(--tg);stroke-width:.8}.rstage .lab{fill:var(--white);stroke:var(--ink);stroke-width:.9}'
 '.rstage .lab.k{fill:url(#rspec);stroke:none}'
 '.rstage .belt{animation:rbelt var(--sp,2.4s) linear infinite}@keyframes rbelt{to{transform:translateX(var(--p,40px))}}'
 '.rstage .dim{stroke:var(--ink);stroke-width:.8;fill:none}.rstage text{font:400 9.5px var(--mono);letter-spacing:.08em;fill:var(--ink);text-transform:uppercase}'
 '.rstage text.g{fill:var(--gra)}.rstage text.big{font:600 34px var(--body);letter-spacing:-.03em;fill:url(#rspec);text-transform:none}'
 '.rstage .beam{position:absolute;top:6%;bottom:6%;width:2px;left:0;background:var(--spec);box-shadow:0 0 18px 2px rgba(111,91,232,.35);opacity:0;pointer-events:none}'
 '.rstage.scan .beam{animation:rbeam .9s cubic-bezier(.45,0,.55,1)}@keyframes rbeam{0%{left:4%;opacity:0}15%{opacity:1}85%{opacity:1}100%{left:96%;opacity:0}}'
 '.rcap{margin:10px 0 0;color:var(--gra);font-size:14px}'
 '.rnums{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:clamp(22px,3vw,34px);border-top:1px solid var(--ink)}'
 '.rnums div{padding:16px 16px 18px 0;border-bottom:1px solid var(--hair)}.rnums div:nth-child(2n){padding-left:16px;border-left:1px solid var(--hair)}'
 '.rnums b{display:block;font-weight:600;font-stretch:80%;letter-spacing:-.03em;font-size:clamp(34px,4.4vw,64px);line-height:1;margin-top:8px;color:var(--ink)}'
 '.rnums div:first-child b{background:var(--spec);-webkit-background-clip:text;background-clip:text;color:transparent}'
 '.rerr{margin:12px 0 0;color:var(--ink)}.rnote{margin-top:14px}'
 '.rform{position:sticky;top:90px}.rform .form{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:18px}'
 '.rform fieldset{border:0;padding:0;margin:0;grid-column:1/-1;display:grid;gap:8px}'
 '.rform fieldset label{display:flex;gap:10px;align-items:center;font:400 15px var(--body);letter-spacing:0;text-transform:none;color:var(--ink);cursor:pointer}'
 '.rform fieldset input{width:auto;accent-color:var(--ink)}.rform legend{font:400 11px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--gra);margin-bottom:6px}'
 '.rform .hide{display:none}.rform .cta{display:inline-block;margin-top:26px}'
 '@media(max-width:900px){.rc{grid-template-columns:1fr}.rform{position:static}}'
 '@media(prefers-reduced-motion:reduce){.rstage .belt,.rstage{animation:none}}'
 '</style>')


STAGE_SVG = ('<svg viewBox="0 0 480 300" role="img" aria-hidden="true"><defs><linearGradient id="rspec" x1="0" x2="1">'
             '<stop offset="0" stop-color="#22B8D6"/><stop offset=".35" stop-color="#6F5BE8"/><stop offset=".7" stop-color="#D9438F"/><stop offset="1" stop-color="#EBA43A"/></linearGradient>'
             '<clipPath id="rclip"><rect id="r-cliprect" x="150" y="0" width="330" height="300"/></clipPath></defs>'
             '<g id="r-web" clip-path="url(#rclip)"><rect class="web" id="r-strip" x="150" y="38" width="340" height="22"/><g class="belt" id="r-belt"></g></g>'
             '<g id="r-rings"></g><circle class="rout" id="r-out" cx="150" cy="160" r="110"/><circle class="rcore" id="r-core" cx="150" cy="160" r="28"/>'
             '<path class="dim" id="r-dimD" d=""/><path class="dim" id="r-dimp" d=""/>'
             '<text id="r-tD" x="0" y="0"></text><text id="r-td" x="150" y="160" text-anchor="middle"></text><text id="r-td2" class="g" x="150" y="172" text-anchor="middle"></text>'
             '<text id="r-tp" class="g" x="0" y="0" text-anchor="middle"></text><text id="r-tm" class="big" x="466" y="284" text-anchor="end"></text></svg>')


def roll_calc(C, P, T):
    t = T["rollCalc"]; l = C["lang"]; u = t[l]; rel = f"/{t['slug']}/"; url = pub(C, l, rel); base = C["site"]["url"].rstrip("/")
    num = lambda n, v, extra="": f'<input name="{n}" type="number" inputmode="decimal" min="0" step="any" value="{v}"{extra}>'
    mats = "".join(f'<option value="{v}">{e(u["mat_" + k])}</option>' for k, v in t["presets"]) + f'<option value="custom">{e(u["mat_custom"])}</option>'
    form = (f'<div class="rform"><span class="mi">02 / {e(u["inputs"])}</span><form class="form" id="rc" onsubmit="return false">'
            f'<fieldset><legend>{e(u["modeLabel"])}</legend><label><input type="radio" name="mode" value="dia" checked> {e(u["modeDia"])}</label>'
            f'<label><input type="radio" name="mode" value="qty"> {e(u["modeQty"])}</label></fieldset>'
            f'<label>{e(u["labelLen"])}{num("len", 100)}</label><label>{e(u["gap"])}{num("gap", 3)}</label>'
            f'<label>{e(u["across"])}{num("across", 1, " step=1 min=1")}</label><label>{e(u["core"])}{num("core", 76)}</label>'
            f'<label class="full">{e(u["material"])}<select name="mat">{mats}</select></label>'
            f'<label class="full hide" data-show="custom">{e(u["thick"])}{num("thick", 0.14)}</label>'
            f'<label data-mode="dia">{e(u["maxDia"])}{num("maxdia", 300)}</label><label class="hide" data-mode="qty">{e(u["perRollIn"])}{num("perroll", 2000, " step=1")}</label>'
            f'<label>{e(u["orderQty"])}{num("order", 20000, " step=1")}</label></form>'
            f'<a class="cta pill" id="o-cta" href="{P}contact/?topic=quote">{e(u["cta"])} ↗</a></div>')
    stage = (f'<div class="rleft"><span class="mi">01 / {e(u["result"])}</span><div class="rstage" id="r-stage">{STAGE_SVG}<i class="beam"></i></div>'
             f'<p class="rcap">{e(u["stageCap"])}</p>'
             f'<div class="rnums" aria-live="polite"><div><span class="mi">{e(u["rLabels"])}</span><b id="o-labels">–</b></div>'
             f'<div><span class="mi">{e(u["rRolls"])}</span><b id="o-rolls">–</b></div>'
             f'<div><span class="mi">{e(u["rDia"])}</span><b id="o-dia">–</b></div><div><span class="mi">{e(u["rLength"])}</span><b id="o-len">–</b></div></div>'
             f'<p class="rerr" id="o-err" hidden>{e(u["invalid"])}</p><p class="mi dim rnote">{e(u["note"])}</p></div>')
    labels = {k: u[k] for k in ("labelLen", "gap", "across", "core", "orderQty", "rLabels", "rDia", "rRolls", "msgIntro", "thick", "tagCore", "tagOuter", "tagPitch")}
    js = ('<script>(function(){var f=document.getElementById("rc"),L=' + json.dumps(labels, ensure_ascii=False) + ',lang=document.documentElement.lang,'
          'nf=function(v,d){return new Intl.NumberFormat(lang,{maximumFractionDigits:d||0}).format(v)},g=function(n){return parseFloat((f.elements[n].value||"").replace(",","."))},'
          '$=function(i){return document.getElementById(i)},cta=$("o-cta"),base=cta.getAttribute("href"),stage=$("r-stage"),cur={},raf={},'
          'red=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches,NS="http://www.w3.org/2000/svg";'
          'function count(id,to,dec,suf){var el=$(id),from=cur[id]==null?to*.6:cur[id],t0=null;cur[id]=to;cancelAnimationFrame(raf[id]);'
          'if(red){el.textContent=nf(to,dec)+(suf||"");return}'
          'var step=function(ts){if(!t0)t0=ts;var k=Math.min(1,(ts-t0)/650),e=1-Math.pow(1-k,3);el.textContent=nf(from+(to-from)*e,dec)+(suf||"");if(k<1)raf[id]=requestAnimationFrame(step)};raf[id]=requestAnimationFrame(step)}'
          'function draw(D,d,pitch,len){var cx=150,cy=160,s=118/Math.max(D,320),R=Math.min(128,D*s),r=Math.max(6,d*s);'
          '$("r-out").setAttribute("r",R);$("r-core").setAttribute("r",r);var rg=$("r-rings");rg.innerHTML="";'
          'for(var x=r+3;x<R-1;x+=3.2){var c=document.createElementNS(NS,"circle");c.setAttribute("class","ring");c.setAttribute("cx",cx);c.setAttribute("cy",cy);c.setAttribute("r",x);rg.appendChild(c)}'
          'var top=cy-R,wy=top-22;$("r-strip").setAttribute("y",wy);$("r-strip").setAttribute("x",cx);$("r-cliprect").setAttribute("x",cx);'
          'var ps=Math.max(16,Math.min(70,pitch*.42)),lw=Math.max(10,ps*(len/pitch)),b=$("r-belt");b.innerHTML="";'
          'for(var i=-1;i<Math.ceil(340/ps)+2;i++){var q=document.createElementNS(NS,"rect");q.setAttribute("class","lab"+(i%4===1?" k":""));q.setAttribute("x",cx+i*ps-ps);q.setAttribute("y",wy+3);q.setAttribute("width",lw);q.setAttribute("height",16);q.setAttribute("rx",1.5);b.appendChild(q)}'
          'b.style.setProperty("--p",ps+"px");b.style.setProperty("--sp",(ps/26).toFixed(2)+"s");'
          'var lx=cx-R-18;$("r-dimD").setAttribute("d","M"+lx+" "+(cy-R)+"V"+(cy+R)+"M"+(lx-5)+" "+(cy-R)+"h10M"+(lx-5)+" "+(cy+R)+"h10");'
          'var tD=$("r-tD");tD.setAttribute("x",lx-8);tD.setAttribute("y",cy+R+16);tD.textContent="Ø "+nf(D)+" mm · "+L.tagOuter;'
          'var td=$("r-td"),td2=$("r-td2"),big=r>=24,ty=big?cy-1:cy+R+32;td.setAttribute("y",ty);td2.setAttribute("y",ty+12);td.setAttribute("x",big?cx:lx-8);td2.setAttribute("x",big?cx:lx-8);'
          'td.setAttribute("text-anchor",big?"middle":"start");td2.setAttribute("text-anchor",big?"middle":"start");td.textContent="Ø "+nf(d)+" mm";td2.textContent=L.tagCore;'
          'var px=Math.max(cx+R+30,300),py=wy+32;$("r-dimp").setAttribute("d","M"+px+" "+py+"h"+ps+"M"+px+" "+(py-4)+"v8M"+(px+ps)+" "+(py-4)+"v8");'
          'var tp=$("r-tp");tp.setAttribute("x",px+ps/2);tp.setAttribute("y",py+16);tp.textContent=nf(pitch,1)+" mm · "+L.tagPitch}'
          'var last="";function run(){var mode=f.querySelector("[name=mode]:checked").value,sel=f.elements.mat,custom=sel.value==="custom";'
          'f.querySelector("[data-show=custom]").classList.toggle("hide",!custom);'
          '[].forEach.call(f.querySelectorAll("[data-mode]"),function(x){x.classList.toggle("hide",x.getAttribute("data-mode")!==mode)});'
          'var len=g("len"),gap=g("gap")||0,ac=Math.max(1,Math.round(g("across")||1)),d=g("core"),t=custom?g("thick"):parseFloat(sel.value),q=g("order"),pitch=len+gap,D,n,m;'
          'var bad=!(len>0&&d>0&&t>0&&pitch>0);'
          'if(!bad&&mode==="dia"){D=g("maxdia");bad=!(D>d);if(!bad){m=Math.PI*(D*D-d*d)/(4*t);n=Math.floor(m/pitch)*ac}}'
          'if(!bad&&mode==="qty"){n=Math.round(g("perroll"));bad=!(n>0);if(!bad){m=Math.ceil(n/ac)*pitch;D=Math.sqrt(d*d+4*t*m/Math.PI)}}'
          '$("o-err").hidden=!bad;if(bad){["o-labels","o-len","o-dia","o-rolls"].forEach(function(i){$(i).textContent="–";cur[i]=null});cta.href=base;return}'
          'var rolls=q>0?Math.ceil(q/n):0;count("o-labels",n,0);count("o-len",m/1000,1," m");count("o-dia",D,0," mm");if(rolls)count("o-rolls",rolls,0);else $("o-rolls").textContent="–";'
          'draw(D,d,pitch,len);$("r-tm").textContent="≈ "+nf(m/1000,1)+" m";var key=[n,Math.round(D)].join();if(key!==last&&last&&!red){stage.classList.remove("scan");void stage.offsetWidth;stage.classList.add("scan")}last=key;'
          'var msg=[L.msgIntro,"- "+L.labelLen+": "+nf(len,1),"- "+L.gap+": "+nf(gap,1),"- "+L.across+": "+ac,"- "+L.core+": "+nf(d,1),'
          '"- "+L.thick+": "+nf(t,3),"- "+L.rLabels+": "+nf(n),"- "+L.rDia+": "+nf(D)+" mm"].concat(q>0?["- "+L.orderQty+": "+nf(q),"- "+L.rRolls+": "+nf(rolls)]:[]).join("\\n");'
          'cta.href=base+"&msg="+encodeURIComponent(msg)}'
          'f.addEventListener("input",run);f.addEventListener("change",run);run()})();</script>')
    how = "".join(f"<p>{md(x, P)}</p>" for x in u["how"])
    rel_links = '<div class="tl">' + "".join(f'<a class="cta" href="{P}{h.lstrip("/")}">{e(tx)} →</a>' for tx, h in u["related"]) + "</div>"
    head = (f'<section class="phead rhero"><span class="mi">{e(u["eyebrow"])}</span><h1 class="mega rv">{e(u["h1a"])} <span>{e(u["h1b"])}</span></h1>'
            f'<p class="lead">{e(u["lead"])}</p></section>')
    body = (head + '<hr class="spl"><section class="sec w"><div class="rc">' + stage + form + "</div></section>"
            f'<hr class="spl"><section class="sec w"><article class="post"><h2>{e(u["howH"])}</h2>{how}<h2>{e(BLOG_FAQ.get(l, "FAQ"))}</h2>' + faq_block(C, u["faq"]) + "</article>"
            f'<div style="margin-top:clamp(40px,5vw,70px)"><span class="mi">{e(C["ui"]["related"])}</span>{rel_links}</div></section>' + talk_ml(C, P))
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "@id": url + "#app", "name": u["h1"], "description": u["description"], "url": url, "inLanguage": l,
          "applicationCategory": "BusinessApplication", "operatingSystem": "Any", "isAccessibleForFree": True,
          "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}, "publisher": {"@id": base + "/#organization"}, "datePublished": t["date"]}
    return shell_ml(C, P, f"{P}{t['slug']}/", {"title": u["title"], "description": u["description"]}, body,
                    extra_head=BLOG_CSS + CALC_CSS + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' + faq_ld(u["faq"]), extra_foot=js)


def design_ml(C, P, T):
    """Label design service page: UltraPixel designs the label from scratch with its AI studio, then prints it."""
    t = T["labelDesign"]; l = C["lang"]; u = t[l]; rel = f"/{t['slug']}/"; url = pub(C, l, rel); base = C["site"]["url"].rstrip("/")
    go = e(studio_link(dict(C, site=dict(C["site"], studioUrl=t["studio"])), "label-design"))
    cta = f'<div class="ctas"><a class="cta pill" href="{go}">{e(u["cta"])} ↗</a><a class="cta pill ghost" href="{P}contact/?topic=quote">{e(C["ui"]["requestQuote"])} ↗</a></div><p class="mi dim">{e(u["ctaNote"])}</p>'
    head = (f'<section class="phead rhero"><span class="mi">{e(u["eyebrow"])}</span><h1 class="mega rv">{e(u["h1a"])} <span>{e(u["h1b"])}</span></h1>'
            f'<p class="lead">{e(u["lead"])}</p>{cta}</section>')
    steps = "".join(f"<h3>{i}. {e(a)}</h3><p>{e(b)}</p>" for i, (a, b) in enumerate(u["steps"], 1))
    ul = lambda xs: "<ul>" + "".join(f"<li>{e(x)}</li>" for x in xs) + "</ul>"
    rel_links = '<div class="tl">' + "".join(f'<a class="cta" href="{P}{h.lstrip("/")}">{e(tx)} →</a>' for tx, h in u["related"]) + "</div>"
    body = (head + '<hr class="spl"><section class="sec w"><article class="post">'
            f'<h2>{e(u["stepsH"])}</h2>{steps}<h2>{e(u["getH"])}</h2>{ul(u["get"])}<h2>{e(u["forH"])}</h2>{ul(u["for"])}'
            f'<h2>{e(u["priceH"])}</h2>' + "".join(f"<p>{e(x)}</p>" for x in u["price"]) +
            f'<p><a class="cta pill" href="{go}">{e(u["cta"])} ↗</a></p>'
            f'<h2>{e(BLOG_FAQ.get(l, "FAQ"))}</h2>' + faq_block(C, u["faq"]) + "</article>"
            f'<div style="margin-top:clamp(40px,5vw,70px)"><span class="mi">{e(u["relatedH"])}</span>{rel_links}</div></section>' + talk_ml(C, P))
    ld = {"@context": "https://schema.org", "@type": "Service", "@id": url + "#service", "name": u["h1a"].rstrip("."), "serviceType": "Label design and label printing",
          "description": u["description"], "url": url, "inLanguage": l, "provider": {"@id": base + "/#organization"}, "areaServed": "Europe",
          "audience": {"@type": "BusinessAudience"},
          "offers": [{"@type": "Offer", "name": u["price"][0], "price": "0", "priceCurrency": "EUR", "url": f'{t["studio"]}/{l}/'},
                     {"@type": "Offer", "name": u["price"][1], "price": "39", "priceCurrency": "EUR", "valueAddedTaxIncluded": False, "url": f'{t["studio"]}/{l}/'}],
          "potentialAction": {"@type": "UseAction", "target": f'{t["studio"]}/{l}/'}}
    return shell_ml(C, P, f"{P}{t['slug']}/", {"title": u["title"], "description": u["description"]}, body,
                    extra_head=BLOG_CSS + f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' + faq_ld(u["faq"]))


CALC_POSTS = {"label-roll-breaks-on-labelling-line", "label-quote-specification-checklist", "how-to-store-label-rolls", "reduce-label-costs"}
BLOG_FAQ = {"en": "Frequently asked questions", "it": "Domande frequenti", "fr": "Questions fréquentes", "de": "Häufige Fragen"}


NO_TR = {"studioUrl", "sameAs", "sameAsHQ", "slug", "key", "image", "img", "id", "url", "lang", "macro", "fx", "shot", "heroImg", "launchUrl", "email", "phone", "whatsapp", "linkedin", "instagram", "formEndpoint", "analyticsEndpoint", "sameAs", "openingHours", "telephone",
         "vatID", "street", "postalCode", "locality", "region", "country", "address", "name", "legalName", "founded"}


def translate(o, T, k=None):
    """Replace every English string that has an entry in the language map; anything missing stays in English."""
    if isinstance(o, dict):
        keep = NO_TR if k != "form" else set()   # form field labels (name, email, country) are words to translate, not data
        return {a: (b if a in keep and not isinstance(b, (dict, list)) else translate(b, T, a)) for a, b in o.items()}
    if isinstance(o, list):
        return [translate(x, T, k) for x in o]
    return T.get(o, o) if isinstance(o, str) else o


def build(launch=False):
    """launch=True (python3 build.py --launch) removes noindex and switches every URL to site.launchUrl."""
    paths = []; blogp = []
    B = json.loads(rd("content/blog.json")) if os.path.exists(os.path.join(ROOT, "content/blog.json")) else None
    TL = json.loads(rd("content/tools.json")) if os.path.exists(os.path.join(ROOT, "content/tools.json")) else None
    for l, m in [(k, v) for k, v in SLUGS.items() if isinstance(v, dict)]:   # pages left at their old (English-word) address by an earlier build: they now live at the address in their language
        if l in LANGS:
            base = ROOT if l == HOME else os.path.join(ROOT, l)
            for old, new in list(m.get("pages", {}).items()) + [(f"blog/{o}", f"blog/{n}") for o, n in m.get("blog", {}).items()]:
                if old != new:
                    shutil.rmtree(os.path.join(base, old), ignore_errors=True)
    for lang in LANGS:
        C = json.loads(rd(f"content/{DEFAULT}.json")); P = "/" if lang == HOME else f"/{lang}/"
        if lang != DEFAULT:
            C = translate(C, json.loads(rd(f"content/i18n/{lang}.json"))); C["lang"] = lang
        if os.path.exists(os.path.join(ROOT, f"content/film-{lang}.json")):   # texts and callout positions for this language's own film label
            ov = json.loads(rd(f"content/film-{lang}.json"))
            for i, it in ov.get("anatomy", {}).items():
                a = C["home"]["anatomy"]["items"][int(i) - 1]; a[2:] = it[-2:]
                if len(it) == 3: a[1] = it[0]
            for i, t in ov.get("panels", {}).items():
                C["film"]["panels"][int(i) - 1][2] = t
        if launch:
            if not C["site"]["launchUrl"]:
                raise SystemExit("Set site.launchUrl in content/en.json before a launch build.")
            cd = C["site"].get("countryDomains", {}); main = C["site"]["launchUrl"].rstrip("/")
            for l in LANGS:
                PUB[l] = cd[l].rstrip("/") if l in cd else main + ("" if l == C["site"]["mainLang"] else "/" + l)
            C["site"]["noindex"] = False; C["site"]["url"] = PUB[HOME] if HOME in cd or HOME == C["site"]["mainLang"] else main
            global SKIP
            if not SKIP:
                SKIP = tuple(f"{x}/" for x in LANGS if elsewhere(x) and x != HOME)
                # pages of an earlier development build left in the folder: the languages of the other domain,
                # and /<root language>/ (the root language lives at the root, e.g. ultrapixel.fr/fr/ was a leftover)
                # root pages of another root language left by the development build (e.g. Italian pages at the root of the ultrapixel.fr package)
                for x, m in SLUGS.items():
                    if x != HOME and isinstance(m, dict):
                        for d in list(m.get("pages", {}).values()) + [f"blog/{n}" for n in m.get("blog", {}).values()]:
                            shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
                for x in SKIP + (f"{HOME}/",):
                    shutil.rmtree(os.path.join(ROOT, x), ignore_errors=True)
        if B and lang in blog_langs(B):
            C["blogNav"] = B["ui"][lang]["nav"]
        if TL and "labelDesign" in TL and lang in TL["labelDesign"]:
            C["designNav"] = (TL["labelDesign"][lang]["foot"], TL["labelDesign"]["slug"])
            if "home" in TL["labelDesign"][lang]:
                C["studioHome"] = {"home": TL["labelDesign"][lang]["home"], "image": TL["labelDesign"].get("homeImage", ""), "slug": TL["labelDesign"]["slug"]}
        if lang == HOME:
            C0 = C
        if lang == DEFAULT:
            CE = C
        out = {P: home_ml(C, P), f"{P}technologies/": tech_ml(C, P), f"{P}work/": work_ml(C, P), f"{P}about/": about_ml(C, P), f"{P}sustainability/": sustain_ml(C, P), f"{P}privacy/": legal_ml(C, P, "privacy"), f"{P}cookies/": legal_ml(C, P, "cookies"), f"{P}terms/": legal_ml(C, P, "terms"),
               f"{P}samples/": form_ml(C, P, "samples", "samples"), f"{P}contact/": form_ml(C, P, "contact", "quote"), f"{P}partners/": form_ml(C, P, "partners", "partner"), f"{P}quote/": quote_ml(C, P)}
        for n, x in enumerate(C["sectors"]):
            out[f'{P}{x["slug"]}/'] = wine_ml(C, P, x) if x["key"] == "wine" else sector_ml(C, P, x, n + 1)
        for x in C["landings"]:
            out[f'{P}{x["slug"]}/'] = landing_ml(C, P, x)
        for path, s in out.items():
            wr(path.lstrip("/") + "index.html", s); paths.append(path)
        if TL and lang in TL["rollCalc"]:
            C["calc"] = (TL["rollCalc"][lang]["h1"], TL["rollCalc"]["slug"], TL["rollCalc"][lang]["lead"])
            wr(f"{P}{TL['rollCalc']['slug']}/index.html".lstrip("/"), roll_calc(C, P, TL)); blogp.append("/" + TL["rollCalc"]["slug"] + "/")
        if TL and "labelDesign" in TL and lang in TL["labelDesign"]:
            wr(f"{P}{TL['labelDesign']['slug']}/index.html".lstrip("/"), design_ml(C, P, TL))
        if B and lang in blog_langs(B):
            wr(f"{P}blog/index.html".lstrip("/"), blog_index(C, P, B)); blogp.append("/blog/")
            for bp in B["posts"]:
                if lang in bp:
                    wr(f"{P}blog/{bp['slug']}/index.html".lstrip("/"), blog_post(C, P, B, bp)); blogp.append(f"/blog/{bp['slug']}/")
        site = C["site"]["url"].rstrip("/")
    wr("assets/film.css", rd("src/film.css")); wr("assets/film.js", rd("src/film.js"))
    rels = [p for p in paths if not any(p.startswith(f"/{l}/") for l in LANGS if l != HOME)]
    if TL:
        rels.append("/" + TL["rollCalc"]["slug"] + "/")
        if "labelDesign" in TL:
            rels.append("/" + TL["labelDesign"]["slug"] + "/")
    loc = lambda l, r: pub(C0, l, r)
    wr("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(
        f"  <url><loc>{loc(l, r)}</loc>" + "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{loc(a, r)}"/>' for a in LANGS) + f'<xhtml:link rel="alternate" hreflang="x-default" href="{loc(XDEF, r)}"/></url>\n'
        for r in rels for l in LANGS if loc(l, r).startswith(site + "/")) + blog_sitemap(B, loc, site) + "</urlset>\n")
    bots = "User-agent: OAI-SearchBot\nAllow: /\n\nUser-agent: ChatGPT-User\nAllow: /\n\n"
    if C0["site"]["blockAiTraining"]:
        bots += "User-agent: GPTBot\nDisallow: /\n\n"
    wr("robots.txt", bots + f"User-agent: *\nAllow: /\n\nSitemap: {site}/sitemap.xml\n")
    wr("llms.txt", llms_txt(C0, CE, B, TL))
    wr("404.html", shell_ml(C0, "/", "/404.html", {"title": "Page not found | UltraPixel", "description": C0["ui"]["notFound"]},
                            phead("404", C0["ui"]["notFound"], mega=False) + f'<section class="sec"><a class="cta pill" href="/">{e(C0["ui"]["backHome"])} ↗</a></section>'))
    print(f"built {len(paths)} pages" + (f" + {len(blogp)} blog pages" if blogp else ""))


HT_BEGIN, HT_END = "# ---- BEGIN addresses in the language of the page (written by build.py --htaccess, do not edit by hand)", "# ---- END addresses in the language of the page"
HT_DOMAIN = {"it": ("ultrapixel.it", ""), "fr": ("ultrapixel.fr", ""), "de": ("ultrapixel.it", "de/")}   # where each language lives: domain, folder


def htaccess_block():
    """301 from the old (English-word) address of each Italian and French page to its address in its language,
    in one hop from every form it was published at (e.g. ultrapixel.it/fr/wine-spirits/ -> ultrapixel.fr/etiquettes-vins-spiritueux/)."""
    out = [HT_BEGIN]
    for l, m in SLUGS.items():
        if l not in HT_DOMAIN or not isinstance(m, dict):
            continue
        dom, pre = HT_DOMAIN[l]; doms = sorted({d for d, _ in HT_DOMAIN.values()})
        pairs = list(m.get("pages", {}).items()) + [(f"blog/{o}", f"blog/{n}") for o, n in m.get("blog", {}).items()]
        for old, new in pairs:
            if old == new:
                continue
            o = re.escape(old).replace("/", "/")
            for d in doms:   # root language: at the root of its own domain or under /<lang>/; a language in a folder: under /<lang>/ on any domain
                src = (f"(?:{l}/)?" if d == dom else f"{l}/") if not pre else pre
                out += [f"RewriteCond %{{HTTP_HOST}} ^(www\\.)?{re.escape(d)}$ [NC]", f"RewriteRule ^{src}{o}(?:/(.*))?$ https://{dom}/{pre}{new}/$1 [R=301,L,NE]"]
    return "\n".join(out + [HT_END])


def write_htaccess():
    """Puts the block above in .htaccess (before section 1b) and points the old ultrapixel.it pages (section 1) straight to the new addresses."""
    f = os.path.join(ROOT, ".htaccess"); t = open(f, encoding="utf-8").read()
    if HT_BEGIN in t:
        t = re.sub(re.escape(HT_BEGIN) + r".*?" + re.escape(HT_END), lambda _: htaccess_block(), t, flags=re.S)
    else:
        t = t.replace("# ---------------------------------------------------------------- 1b.", htaccess_block() + "\n\n# ---------------------------------------------------------------- 1b.", 1)
    t = re.sub(r"(https://ultrapixel\.it)(/[^\s\[]*)", lambda m: m.group(1) + lrel("it", m.group(2)), t)
    open(f, "w", encoding="utf-8").write(t)
    print("wrote .htaccess")


if __name__ == "__main__":
    import sys
    if "--htaccess" in sys.argv:
        write_htaccess(); sys.exit()
    # --home=fr serves another language at the root (e.g. for a country domain); the languages keep the same folders otherwise
    for a in sys.argv:
        if a.startswith("--form-endpoint="):
            FORM_ENDPOINT = a[16:]
        if a.startswith("--quote-api="):
            QUOTE_API = a[12:].rstrip("/")
        if a.startswith("--home=") and a[7:] in LANGS:
            HOME = a[7:]; LANGS.remove(HOME); LANGS.insert(0, HOME)
    XDEF = HOME if "--launch" not in sys.argv else DEFAULT   # launch: x-default = English, for visitors who read none of the other languages
    build(launch="--launch" in sys.argv)
