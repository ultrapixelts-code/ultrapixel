"""Pagina dello studio resa sul server in ogni lingua: /it/, /en/, /fr/, /de/.

Google e gli assistenti AI leggono l'HTML così come arriva dal server, senza eseguire JavaScript:
per questo titolo, descrizione, titoli, testi del servizio, FAQ e dati strutturati sono già nella lingua dell'URL.
Il modello è static/index.html con i segnaposto {{...}}; i testi dell'area del servizio (.info-l) sono nel modello
in tutte e 4 le lingue e qui restano solo quelli della lingua della pagina. FAQ e offerte dei dati strutturati
sono lette da quei testi, così le due cose non possono divergere.
"""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ORIGIN = "https://studio.ultrapixel.it"
LINGUE = ("it", "en", "fr", "de")
X_DEFAULT = "en"   # hreflang x-default e "/" senza lingua: inglese, la versione per chi non legge le altre lingue

# il francese vive su ultrapixel.fr, le altre lingue su ultrapixel.it
SITO = {"it": "https://ultrapixel.it/", "en": "https://ultrapixel.it/en/", "fr": "https://ultrapixel.fr/", "de": "https://ultrapixel.it/de/"}
DOMINIO = {"it": "ultrapixel.it", "en": "ultrapixel.it", "fr": "ultrapixel.fr", "de": "ultrapixel.it"}
OG_LOCALE = {"it": "it_IT", "en": "en_GB", "fr": "fr_FR", "de": "de_DE"}

T = {
    "it": {
        "title": "Disegna la tua etichetta online e stampala | UltraPixel Studio",
        "desc": "Descrivi il prodotto e in pochi minuti vedi tre proposte di etichetta sul tuo contenitore. Poi UltraPixel prepara il file e stampa le etichette in Italia. Si inizia gratis.",
        "cta": "Disegna la tua etichetta",
        "h1b": "Noi la prepariamo per la stampa e la stampiamo.",
        "eyebrow": "Il tuo grafico, adesso",
        "answer": "UltraPixel Studio è il servizio online di progettazione etichette di UltraPixel, etichettificio italiano, per aziende e professionisti che non hanno un grafico. "
                  "Descrivi il prodotto e in pochi minuti vedi tre proposte sul tuo contenitore, con i primi 2 giri gratuiti; poi UltraPixel prepara il file di stampa e stampa le etichette.",
        "sub": "Scrivi come lo diresti a un grafico: cosa vendi, che contenitore usi, che stile ti piace. Carica foto del flacone, il logo o una bozza. Vedrai le proposte sul tuo contenitore.",
        "back": "Torna al sito",
        "free": "Gratis e senza registrazione: le prime proposte sul tuo contenitore in 2–3 minuti.",
    },
    "en": {
        "title": "Design your label online and get it printed | UltraPixel Studio",
        "desc": "Describe your product and see three label designs on your own bottle or jar in minutes. Then UltraPixel prepares the print file and prints the labels in Italy. Free to start.",
        "cta": "Design your label",
        "h1b": "We make it print-ready and print it.",
        "eyebrow": "Your label designer, right now",
        "answer": "UltraPixel Studio is an online label design service from the Italian label printer UltraPixel, for companies and professionals without a designer. "
                  "You describe your product and see three label designs on your own container in a few minutes, with the first 2 rounds free; UltraPixel then prepares the print file and prints the labels.",
        "sub": "Write it as you would to a designer: what you sell, which container, the style you like. Upload photos of the bottle, your logo or a sketch. You will see the proposals on your own container.",
        "back": "Back to the site",
        "free": "Free, no sign-up: your first proposals on your own container in 2–3 minutes.",
    },
    "fr": {
        "title": "Dessinez votre étiquette en ligne et faites-la imprimer | UltraPixel Studio",
        "desc": "Décrivez votre produit et voyez en quelques minutes trois propositions d'étiquette sur votre contenant. UltraPixel prépare ensuite le fichier et imprime les étiquettes. Gratuit pour commencer.",
        "cta": "Dessinez votre étiquette",
        "h1b": "Nous la préparons pour l'impression et l'imprimons.",
        "eyebrow": "Votre graphiste, tout de suite",
        "answer": "UltraPixel Studio est le service en ligne de création d'étiquettes d'UltraPixel, imprimeur d'étiquettes italien, pour les entreprises et professionnels sans graphiste. "
                  "Vous décrivez votre produit et voyez en quelques minutes trois propositions sur votre contenant, les 2 premiers tours étant gratuits ; UltraPixel prépare ensuite le fichier d'impression et imprime les étiquettes.",
        "sub": "Écrivez comme vous le diriez à un graphiste : ce que vous vendez, le contenant, le style qui vous plaît. Ajoutez des photos du flacon, votre logo ou une esquisse. Vous verrez les propositions sur votre propre contenant.",
        "back": "Retour au site",
        "free": "Gratuit et sans inscription : vos premières propositions sur votre contenant en 2 à 3 minutes.",
    },
    "de": {
        "title": "Etikett online gestalten und drucken lassen | UltraPixel Studio",
        "desc": "Beschreiben Sie Ihr Produkt und sehen Sie in wenigen Minuten drei Etikettenentwürfe auf Ihrem Behälter. Danach erstellt UltraPixel die Druckdatei und druckt die Etiketten in Italien. Kostenlos starten.",
        "cta": "Gestalten Sie Ihr Etikett",
        "h1b": "Wir machen es druckfertig und drucken es.",
        "eyebrow": "Ihr Grafiker, jetzt sofort",
        "answer": "UltraPixel Studio ist der Online-Service der italienischen Etikettendruckerei UltraPixel für die Gestaltung von Etiketten, für Unternehmen und Selbstständige ohne Grafiker. "
                  "Sie beschreiben Ihr Produkt und sehen in wenigen Minuten drei Entwürfe auf Ihrem Behälter, die ersten 2 Runden sind kostenlos; danach erstellt UltraPixel die Druckdatei und druckt die Etiketten.",
        "sub": "Schreiben Sie es so, wie Sie es einem Grafiker sagen würden: was Sie verkaufen, welcher Behälter, welcher Stil Ihnen gefällt. Laden Sie Fotos der Flasche, Ihr Logo oder einen Entwurf hoch. Sie sehen die Vorschläge auf Ihrem eigenen Behälter.",
        "back": "Zurück zur Website",
        "free": "Kostenlos und ohne Anmeldung: Ihre ersten Vorschläge auf Ihrem Behälter in 2–3 Minuten.",
    },
}


def url(lg):
    return f"{ORIGIN}/{lg}/"


def scegli_lingua(accept_language):
    """Lingua dall'intestazione Accept-Language (non più usata per redirigere: "/" va sempre in inglese); senza indicazioni: inglese."""
    best, bq = None, -1.0
    for i, part in enumerate((accept_language or "").split(",")):
        bits = part.strip().split(";")
        code = bits[0].strip().lower()[:2]
        q = 1.0
        for b in bits[1:]:
            if b.strip().startswith("q="):
                try:
                    q = float(b.strip()[2:])
                except ValueError:
                    q = 0.0
        if code in LINGUE and q > bq:
            best, bq = code, q - i * 1e-6   # a parità di peso vince la prima
    return best or X_DEFAULT


_CACHE = {}


def _modello():
    p = os.path.join(HERE, "static", "index.html")
    m = os.path.getmtime(p)
    if _CACHE.get("m") != m:
        _CACHE["m"], _CACHE["t"] = m, open(p, encoding="utf-8").read()
        _CACHE.pop("pagine", None)
    return _CACHE["t"]


def _testo(frammento):
    return html.unescape(re.sub(r"<[^>]+>", "", frammento)).strip()


def _blocco_info(modello, lg):
    m = re.search(r'<div class="info-l" lang="%s">.*?</p></div>(?=<div class="info-l"|</section>)' % lg, modello, re.S)
    return m.group(0) if m else ""


def _jsonld(lg, info):
    t = T[lg]
    faq = [{"@type": "Question", "name": _testo(q), "acceptedAnswer": {"@type": "Answer", "text": _testo(a)}}
           for q, a in re.findall(r"<details><summary>(.*?)</summary><p>(.*?)</p></details>", info, re.S)]
    prezzo = re.search(r"<h3>[^<]*</h3>((?:<p>.*?</p>){2,3})<h3>", info, re.S)
    righe = [_testo(p) for p in re.findall(r"<p>(.*?)</p>", prezzo.group(1), re.S)] if prezzo else []
    offerte = []
    if len(righe) >= 2:
        offerte = [{"@type": "Offer", "name": righe[0], "price": "0", "priceCurrency": "EUR"},
                   {"@type": "Offer", "name": righe[1], "price": "39", "priceCurrency": "EUR", "valueAddedTaxIncluded": False}]
    app_ = {"@type": "WebApplication", "@id": ORIGIN + "/#app", "name": "UltraPixel Studio", "alternateName": t["cta"],
            "url": url(lg), "description": t["desc"], "applicationCategory": "DesignApplication", "operatingSystem": "Any",
            "inLanguage": lg, "isAccessibleForFree": True, "offers": offerte, "provider": {"@id": "https://ultrapixel.it/#organization"}}
    pagina = {"@type": "WebPage", "@id": url(lg) + "#page", "url": url(lg), "name": t["title"], "description": t["desc"],
              "inLanguage": lg, "about": {"@id": ORIGIN + "/#app"}, "isPartOf": {"@type": "WebSite", "@id": ORIGIN + "/#site", "name": "UltraPixel Studio", "url": ORIGIN + "/"}}
    org = {"@type": "Organization", "@id": "https://ultrapixel.it/#organization", "name": "UltraPixel", "legalName": "UltraPixel Srl",
           "url": "https://ultrapixel.it/", "logo": "https://ultrapixel.it/assets/logo.png"}
    graph = [app_, pagina, org]
    if faq:
        graph.append({"@type": "FAQPage", "@id": url(lg) + "#faq", "inLanguage": lg, "mainEntity": faq})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")


def _head(lg, info, indicizza=True):
    t, e = T[lg], html.escape
    r = [f"<title>{e(t['title'])}</title>",
         f'<meta name="description" content="{e(t["desc"])}">']
    if not indicizza:
        r.append('<meta name="robots" content="noindex">')
    r.append(f'<link rel="canonical" href="{url(lg)}">')
    for x in LINGUE:
        r.append(f'<link rel="alternate" hreflang="{x}" href="{url(x)}">')
    r.append(f'<link rel="alternate" hreflang="x-default" href="{url(X_DEFAULT)}">')
    r += ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="UltraPixel Studio">',
          f'<meta property="og:title" content="{e(t["title"])}">', f'<meta property="og:description" content="{e(t["desc"])}">',
          f'<meta property="og:url" content="{url(lg)}">', f'<meta property="og:locale" content="{OG_LOCALE[lg]}">']
    r += [f'<meta property="og:locale:alternate" content="{OG_LOCALE[x]}">' for x in LINGUE if x != lg]
    r += ['<meta property="og:image" content="https://ultrapixel.it/assets/macro-1.webp">', '<meta name="twitter:card" content="summary_large_image">',
          f'<script type="application/ld+json">{_jsonld(lg, info)}</script>']
    return "\n".join(r)


def _h1(lg):
    t, e = T[lg], html.escape
    s = t["cta"].rstrip(".")
    i = s.rfind(" ")
    return f'<span>{e(s[:i + 1])}<em>{e(s[i + 1:])}.</em></span><span>{e(t["h1b"])}</span>'


def rendi(lg, indicizza=True):
    """HTML completo della pagina dello studio nella lingua lg."""
    modello = _modello()
    chiave = (lg, indicizza)
    pagine = _CACHE.setdefault("pagine", {})
    if chiave in pagine:
        return pagine[chiave]
    t, e = T[lg], html.escape
    info = _blocco_info(modello, lg)
    out = re.sub(r'<div class="info-l" lang="(it|en|fr|de)">.*?</p></div>(?=<div class="info-l"|</section>)',
                 lambda m: m.group(0) if m.group(1) == lg else "", modello, flags=re.S)
    valori = {"LANG": lg, "HEAD": _head(lg, info, indicizza), "H1": _h1(lg), "EYEBROW": e(t["eyebrow"]), "ANSWER": e(t["answer"]), "SUB": e(t["sub"]),
              "HOME": SITO[lg], "DOMINIO": DOMINIO[lg], "BACK": e(t["back"]), "CTA": e(t["cta"]), "FREE": e(t["free"])}
    out = re.sub(r"\{\{([A-Z0-9]+)\}\}", lambda m: valori.get(m.group(1), m.group(0)), out)
    pagine[chiave] = out
    return out


def sitemap():
    righe = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for lg in LINGUE:
        righe.append(f"  <url><loc>{url(lg)}</loc>")
        for x in LINGUE:
            righe.append(f'    <xhtml:link rel="alternate" hreflang="{x}" href="{url(x)}"/>')
        righe.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url(X_DEFAULT)}"/>')
        righe.append("  </url>")
    righe.append("</urlset>")
    return "\n".join(righe) + "\n"


LLMS = """# UltraPixel Studio

> UltraPixel Studio is an online label design service from UltraPixel, an Italian label printer in San Dorligo della Valle (Trieste). Design your label: a company describes its product, sees three label designs on its own container in a few minutes, and UltraPixel then prepares the print file and prints the labels. Proposals are generated with artificial intelligence and are indicative; UltraPixel sends a final proof and the price before printing.

- Who it is for: companies and professionals with a VAT number who need a product label and have no designer, or only a logo or a sketch (wine, spirits, beer, cosmetics, food, honey and jam, olive oil, supplements, technical products).
- Price: the first round of proposals needs no sign-up; with a business email the next 2 rounds are free too. 10 more rounds cost €39 + VAT, an advance on the graphic design that is deducted from the print order. Label printing is quoted separately with the final proof.
- Time: first proposals in about 2–3 minutes; UltraPixel replies within one working day after a proposal is chosen.
- The print file is prepared by UltraPixel's prepress designer and is not delivered without a print order.

## Pages

- [Disegna la tua etichetta (italiano)](https://studio.ultrapixel.it/it/)
- [Design your label (English)](https://studio.ultrapixel.it/en/)
- [Dessinez votre étiquette (français)](https://studio.ultrapixel.it/fr/)
- [Gestalten Sie Ihr Etikett (Deutsch)](https://studio.ultrapixel.it/de/)
- [Studio terms](https://studio.ultrapixel.it/condizioni?lang=en)

## UltraPixel

- [UltraPixel, custom self-adhesive labels](https://ultrapixel.it/en/)
- [Label design service](https://ultrapixel.it/en/label-design/)
- [Contact](https://ultrapixel.it/en/contact/) · info@ultrapixel.it · +39 040 817222
"""


# ——— pagina di conferma dopo la richiesta di prezzo e bozza: un indirizzo suo per lingua, non indicizzata ———
GRAZIE = {"it": "grazie", "en": "thank-you", "fr": "merci", "de": "danke"}

G = {
    "it": {"title": "Richiesta ricevuta | UltraPixel Studio", "eyebrow": "Richiesta ricevuta", "h1": "Grazie, abbiamo ricevuto la tua richiesta.",
           "prop": "Proposta scelta:", "next": "Cosa succede adesso",
           "steps": ["Il nostro grafico controlla il file e prepara la bozza di stampa.",
                     "Entro un giorno lavorativo ti mandiamo per email il prezzo e la bozza da approvare.",
                     "Senza la tua approvazione non stampiamo nulla."],
           "mail": "Ti abbiamo mandato una mail di conferma. Se non la vedi, controlla la cartella spam.",
           "contact": "Domande o modifiche?", "studio": "Torna alle tue proposte", "site": "Vai al sito UltraPixel"},
    "en": {"title": "Request received | UltraPixel Studio", "eyebrow": "Request received", "h1": "Thank you, we have received your request.",
           "prop": "Chosen proposal:", "next": "What happens now",
           "steps": ["Our designer checks the file and prepares the print proof.",
                     "Within one working day we email you the price and the proof to approve.",
                     "Nothing is printed without your approval."],
           "mail": "We have sent you a confirmation email. If you cannot see it, please check your spam folder.",
           "contact": "Questions or changes?", "studio": "Back to your proposals", "site": "Go to the UltraPixel website"},
    "fr": {"title": "Demande reçue | UltraPixel Studio", "eyebrow": "Demande reçue", "h1": "Merci, nous avons bien reçu votre demande.",
           "prop": "Proposition choisie :", "next": "La suite",
           "steps": ["Notre graphiste vérifie le fichier et prépare le BAT.",
                     "Sous un jour ouvré, nous vous envoyons par e-mail le prix et le BAT à valider.",
                     "Rien n'est imprimé sans votre accord."],
           "mail": "Nous vous avons envoyé un e-mail de confirmation. Si vous ne le voyez pas, vérifiez vos spams.",
           "contact": "Des questions ou des modifications ?", "studio": "Retour à vos propositions", "site": "Aller sur le site UltraPixel"},
    "de": {"title": "Anfrage erhalten | UltraPixel Studio", "eyebrow": "Anfrage erhalten", "h1": "Vielen Dank, wir haben Ihre Anfrage erhalten.",
           "prop": "Gewählter Vorschlag:", "next": "Wie es weitergeht",
           "steps": ["Unser Grafiker prüft die Datei und erstellt den Druckproof.",
                     "Innerhalb eines Werktags senden wir Ihnen per E-Mail Preis und Proof zur Freigabe.",
                     "Ohne Ihre Freigabe wird nichts gedruckt."],
           "mail": "Wir haben Ihnen eine Bestätigung per E-Mail geschickt. Falls Sie sie nicht sehen, prüfen Sie bitte den Spam-Ordner.",
           "contact": "Fragen oder Änderungen?", "studio": "Zurück zu Ihren Vorschlägen", "site": "Zur UltraPixel-Website"},
}


def url_grazie(lg):
    return f"/{lg}/{GRAZIE[lg]}/"


def _tag_head():
    """Consenso e Google Tag Manager: gli stessi della pagina dello studio, copiati dal modello."""
    m = re.search(r"(<script>window\.dataLayer.*?<!-- End Google Tag Manager -->)", _modello(), re.S)
    return m.group(1) if m else ""


def grazie(lg):
    g, e = G[lg], html.escape
    passi = "".join(f"<li>{e(x)}</li>" for x in g["steps"])
    return f"""<!doctype html>
<html lang="{lg}">
<head>
<meta charset="utf-8">
{_tag_head()}
<script src="/static/tag.js?v=2" defer></script>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(g["title"])}</title>
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="/static/favicon.svg" type="image/svg+xml">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,300..800&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--cer:#F4F4F0;--white:#fff;--ink:#101214;--gra:#34383B;--tgt:#686D71;--hair:rgba(167,173,176,.5);--spec:linear-gradient(90deg,#22B8D6,#6F5BE8,#D9438F,#EBA43A);
--body:"Archivo","Helvetica Neue",Arial,sans-serif;--mono:"DM Mono",ui-monospace,Menlo,monospace}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--cer);color:var(--ink);font:400 16px/1.5 var(--body)}}
header{{display:flex;align-items:center;justify-content:space-between;padding:16px clamp(16px,4.4vw,72px);border-bottom:1px solid var(--hair)}}
header img{{height:34px;width:auto;display:block}}.mi{{font:400 11px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--tgt)}}
main{{max-width:720px;margin:0 auto;padding:clamp(32px,7vw,88px) clamp(16px,4.4vw,32px)}}
h1{{font:800 clamp(32px,5vw,52px)/1.02 var(--body);letter-spacing:-.02em;margin:12px 0 18px;font-stretch:75%;text-transform:uppercase}}
.ok{{display:inline-grid;place-items:center;width:44px;height:44px;border-radius:50%;background:var(--ink);color:var(--cer);font-size:22px}}
.prop{{margin:0 0 28px;color:var(--gra)}}.prop b{{color:var(--ink)}}
h2{{font:500 12px var(--mono);letter-spacing:.14em;text-transform:uppercase;margin:0 0 12px}}
ol{{margin:0 0 28px;padding:0;list-style:none;border-top:1px solid var(--hair)}}ol li{{padding:14px 0;border-bottom:1px solid var(--hair);display:flex;gap:14px}}
ol li::before{{content:counter(i,decimal-leading-zero);counter-increment:i;font:400 12px var(--mono);color:var(--tgt);padding-top:3px}}ol{{counter-reset:i}}
.note{{color:var(--tgt);font-size:14px}}.ct{{margin:28px 0;padding:16px;border:1px solid var(--hair);background:var(--white)}}.ct a{{color:var(--ink)}}
.btns{{display:flex;flex-wrap:wrap;gap:10px}}.btn{{display:inline-block;padding:14px 20px;border-radius:999px;border:1px solid var(--ink);background:var(--ink);color:var(--cer);
font:500 11.5px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;text-decoration:none}}.btn.g{{background:none;color:var(--ink)}}
.bar{{height:3px;background:var(--spec);margin-top:24px;max-width:120px}}
</style>
</head>
<body>
<header><a href="{url(lg)}"><img src="/static/logo.png" alt="UltraPixel Studio"></a><span class="mi">UltraPixel Studio</span></header>
<main>
  <span class="ok" aria-hidden="true">✓</span>
  <p class="mi" style="margin:18px 0 0">{e(g["eyebrow"])}</p>
  <h1>{e(g["h1"])}</h1>
  <p class="prop" id="prop" hidden>{e(g["prop"])} <b id="pn"></b></p>
  <h2>{e(g["next"])}</h2>
  <ol>{passi}</ol>
  <p class="note">{e(g["mail"])}</p>
  <div class="ct">{e(g["contact"])} <a href="mailto:info@ultrapixel.it">info@ultrapixel.it</a> · <a href="tel:+39040817222">+39 040 817222</a></div>
  <div class="btns"><a class="btn" href="{url(lg)}">{e(g["studio"])}</a><a class="btn g" href="{SITO[lg]}">{e(g["site"])}</a></div>
  <div class="bar"></div>
</main>
<script>(function(){{try{{var n=sessionStorage.getItem('up_grazie');if(n){{document.getElementById('pn').textContent=n;document.getElementById('prop').hidden=false}}
var v=sessionStorage.getItem('up_v')||'';fetch('/api/ev',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{e:'grazie',v:v,lang:'{lg}'}}),keepalive:true}})}}catch(e){{}}}})()</script>
</body>
</html>
"""
