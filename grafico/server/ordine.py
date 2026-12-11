"""Pagina "dati + pagamento" per i nuovi clienti, collegata a un preventivo.

Giro: UltraPixel crea un link personale per un preventivo accettato (pagina interna /ordini, o POST /api/ordini) ->
il cliente apre /ordine/<token>, vede il riepilogo, inserisce i dati di fatturazione (P.IVA con controllo VIES) ->
paga il 100% con carta (Stripe Checkout, stessa chiave dello studio) o sceglie il bonifico anticipato ->
l'amministrazione riceve una mail con i dati per l'anagrafica e la fattura.

L'importo non arriva mai dal browser: è quello salvato con il link. I dati stanno in SQLite accanto agli account (ORDINI_DB).

Variabili d'ambiente:
  ORDINI_NOTIFY_TO   chi riceve dati e avvisi di pagamento (più indirizzi separati da virgola)
  ORDINI_KEY_SHA     sha256 della chiave della pagina interna /ordini (se manca vale ADMIN_SHA dello studio)
  BONIFICO_IBAN, BONIFICO_BIC, BONIFICO_BANCA, BONIFICO_INTESTATARIO   coordinate mostrate al cliente; senza IBAN il bonifico non è offerto
  ORDINI_PROVA=1     solo sul servizio di prova e solo senza STRIPE_SECRET_KEY: la carta è simulata; le mail partono solo se SMTP_* è configurato (si leggono comunque in /ordini)
"""
import hashlib, json, os, re, secrets, sqlite3, threading, time, urllib.error
from flask import jsonify, request, send_from_directory, abort, redirect
import account

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("ORDINI_DB") or os.path.join(os.path.dirname(account.DB), "ordini.db")
LINGUE = ("it", "en", "fr", "de")
LINK_OK = re.compile(r"^https://(ultrapixel|ultrapixelfr)\.madiwor\.net/[\w\-./?=&%]{1,300}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{20,40}$")
CAMPI = ("paese", "piva", "ragione", "indirizzo", "cap", "citta", "provincia", "cf", "sdi", "pec", "referente", "email", "telefono", "email_amm", "consegna", "note")
_L = threading.Lock()


def _db():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row
    return c

def init():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    with _L, _db() as c:
        c.executescript("""
        create table if not exists ordine(id integer primary key, token text unique not null, preventivo text not null, link text, cliente text, lingua text,
          righe text, netto real, creato real, stato text default 'aperto', metodo text, dati text, dati_il real, piva_ok integer default 0,
          aliquota real, iva real, totale real, regime text, sessione text, stripe_pi text, scelto_il real, pagato_il real);
        create table if not exists posta(t real, ordine integer, a text, oggetto text, testo text, inviata integer);
        """)
        for col in ("email text", "auto integer default 0"):
            try:
                c.execute("alter table ordine add column " + col)
            except sqlite3.OperationalError:
                pass   # già presente

def prova():
    return os.environ.get("ORDINI_PROVA") == "1" and not os.environ.get("STRIPE_SECRET_KEY")

def carta_attiva():
    return bool(os.environ.get("STRIPE_SECRET_KEY")) or prova()

def banca():
    if not os.environ.get("BONIFICO_IBAN"):
        return None
    return {"iban": os.environ["BONIFICO_IBAN"], "bic": os.environ.get("BONIFICO_BIC", ""), "banca": os.environ.get("BONIFICO_BANCA", ""),
            "intestatario": os.environ.get("BONIFICO_INTESTATARIO", "UltraPixel S.r.l.")}

def eur(x):
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")

def piva_it_ok(p):
    """Cifra di controllo della partita IVA italiana (11 cifre)."""
    if not re.fullmatch(r"\d{11}", p or ""):
        return False
    s = 0
    for i, ch in enumerate(p):
        n = int(ch)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return s % 10 == 0

def regime_iva(paese, piva_ok):
    """(aliquota, dicitura per la fattura). Vendita di beni (etichette) ad aziende: da confermare con il commercialista."""
    p = (paese or "").upper()
    if p == "IT":
        return .22, "IVA 22%"
    if p in account.UE:
        if piva_ok:
            return 0.0, "Cessione intracomunitaria non imponibile IVA (art. 41 D.L. 331/93)"
        return .22, "IVA 22% (P.IVA UE non verificata in VIES)"
    return 0.0, "Cessione all'esportazione non imponibile IVA (art. 8 D.P.R. 633/72)"

RIF = {"it": ("preventivo", "n."), "en": ("quote", "ref."), "fr": ("devis", "réf."), "de": ("Angebot", "Nr.")}
RIGA = {"it": "Ordine etichette", "en": "Label order", "fr": "Commande d'étiquettes", "de": "Etikettenbestellung"}
TLD = {"it": "it", "fr": "fr", "be": "fr", "de": "de", "at": "de"}

def rif(o, lg="it"):
    """«preventivo 102449187» se c'è il numero Madiwor, altrimenti «n. UP-0007»."""
    return f"{RIF[lg][1 if o['auto'] else 0]} {o['preventivo']}"

def causale(o):
    return f"Ordine {o['preventivo']}" if o["auto"] else rif(o).capitalize()

def _riga(r):
    o = dict(r); o["righe"] = json.loads(o["righe"] or "[]"); o["dati"] = json.loads(o["dati"] or "null")
    return o

def per_token(t):
    if not TOKEN_RE.match(t or ""):
        return None
    with _db() as c:
        r = c.execute("select * from ordine where token=?", (t,)).fetchone()
    return _riga(r) if r else None

def pubblico(o):
    b = banca()
    return {"preventivo": o["preventivo"], "auto": bool(o["auto"]), "email": o["email"], "link": o["link"], "cliente": o["cliente"], "lingua": o["lingua"], "righe": o["righe"], "netto": o["netto"],
            "stato": o["stato"], "metodo": o["metodo"], "dati": o["dati"], "piva_ok": bool(o["piva_ok"]), "aliquota": o["aliquota"], "iva": o["iva"],
            "totale": o["totale"], "regime": o["regime"], "carta": carta_attiva(), "bonifico": bool(b),
            "banca": ({**b, "causale": causale(o)} if b and o["dati"] else None), "prova": prova()}

def crea(d):
    """Nuovo link: bastano email del cliente e importo senza IVA. Facoltativi: preventivo (n. Madiwor), link, cliente, lingua, righe.
    Restituisce (ordine, errore)."""
    email = str(d.get("email") or "").strip().lower()[:120]
    if not re.fullmatch(r"[^@\s]{1,64}@[^@\s]+\.[A-Za-z]{2,}", email):
        return None, "email"
    lg = d.get("lingua") if d.get("lingua") in LINGUE else TLD.get(email.rsplit(".", 1)[-1], "en")
    righe = []
    for r in (d.get("righe") or [])[:30]:
        try:
            imp = round(float(str(r.get("importo", "")).replace(",", ".")), 2)
        except ValueError:
            return None, "importo"
        descr = str(r.get("descrizione") or "").strip()[:300]
        if descr and imp > 0:
            righe.append({"descrizione": descr, "quantita": str(r.get("quantita") or "").strip()[:30], "importo": imp})
    if not righe:
        try:
            imp = round(float(str(d.get("importo", "")).replace(",", ".")), 2)
        except ValueError:
            return None, "importo"
        if not 0 < imp < 1000000:
            return None, "importo"
        righe = [{"descrizione": RIGA[lg], "quantita": "", "importo": imp}]
    link = str(d.get("link") or "").strip()
    if link and not LINK_OK.match(link):
        return None, "link"
    prev = str(d.get("preventivo") or "").strip()[:40]
    t = secrets.token_urlsafe(18)
    with _L, _db() as c:
        if not prev:
            prev = "UP-%04d" % ((c.execute("select coalesce(max(id),0) from ordine").fetchone()[0]) + 1)
            auto = 1
        else:
            auto = 0
        c.execute("insert into ordine(token,preventivo,auto,email,link,cliente,lingua,righe,netto,creato) values(?,?,?,?,?,?,?,?,?,?)",
                  (t, prev, auto, email, link, str(d.get("cliente") or "").strip()[:120], lg, json.dumps(righe, ensure_ascii=False), round(sum(r["importo"] for r in righe), 2), time.time()))
    return per_token(t), None

def invia_link(o, base):
    """Mail al cliente con il link personale."""
    lg = o["lingua"]; t = T[lg]
    _posta(o, o["email"], t["ls"], t["l"].format(p=rif(o, lg), n=eur(o["netto"]), u=f"{base}/ordine/{o['token']}"))

def salva_dati(o, d):
    """Valida e salva i dati di fatturazione, calcola IVA e totale. Restituisce (ordine, errore, campo)."""
    if o["stato"] in ("pagato", "annullato"):
        return None, "chiuso", None
    x = {k: str(d.get(k) or "").strip()[:300] for k in CAMPI}
    x["paese"] = x["paese"].upper()[:2]; x["piva"] = account.pulisci_piva(x["paese"], x["piva"]); x["email"] = x["email"].lower()
    x["sdi"] = x["sdi"].upper(); x["provincia"] = x["provincia"].upper()[:2]; x["note"] = x["note"][:600]; x["consegna"] = str(d.get("consegna") or "").strip()[:600]
    for k in ("paese", "piva", "ragione", "indirizzo", "cap", "citta", "referente", "email"):
        if not x[k]:
            return None, "campi", k
    if not re.fullmatch(r"[A-Z]{2}", x["paese"]):
        return None, "campi", "paese"
    for k in ("email", "email_amm", "pec"):
        if x[k] and not re.fullmatch(r"[^@\s]{1,64}@[^@\s]+\.[A-Za-z]{2,}", x[k]):
            return None, "email", k
    ok = False
    if x["paese"] == "IT":
        if not piva_it_ok(x["piva"]):
            return None, "piva", "piva"
        if not re.fullmatch(r"[A-Z0-9]{7}", x["sdi"]) and not x["pec"]:
            return None, "sdi", "sdi"
        ok = True
    elif x["paese"] in account.UE:
        if not re.fullmatch(r"[A-Z0-9]{5,14}", x["piva"]):
            return None, "piva", "piva"
        v, _, _ = account.vies(x["paese"], x["piva"])
        if v is False:
            return None, "piva", "piva"
        ok = bool(v)
    al, reg = regime_iva(x["paese"], ok); iva = round(o["netto"] * al, 2)
    with _L, _db() as c:
        c.execute("update ordine set dati=?, dati_il=?, piva_ok=?, aliquota=?, iva=?, totale=?, regime=? where id=?",
                  (json.dumps(x, ensure_ascii=False), time.time(), int(ok), al, iva, round(o["netto"] + iva, 2), reg, o["id"]))
    return per_token(o["token"]), None, None


# ——— mail ———
def _posta(o, a, oggetto, testo):
    inviata = 0
    if account.smtp_ok():   # anche sul servizio di prova, se la posta è configurata
        for dest in [s.strip() for s in a.split(",") if s.strip()]:
            try:
                account.invia_mail(dest, oggetto, testo); inviata = 1
            except Exception as ex:   # la mail non deve mai fermare il pagamento
                print("ordine: mail non inviata a", dest, ex, flush=True)
    with _L, _db() as c:
        c.execute("insert into posta values(?,?,?,?,?,?)", (time.time(), o["id"], a, oggetto, testo, inviata))

def notify_to():
    return os.environ.get("ORDINI_NOTIFY_TO", "silvia.kuhar@ultrapixel.it")

def scheda(o):
    x = o["dati"] or {}
    r = ["Dati per l'anagrafica e la fattura in Spring:",
         f"Ragione sociale: {x.get('ragione')}",
         f"P.IVA: {x.get('paese')} {x.get('piva')}" + ("" if x.get("paese") == "IT" else f" (VIES: {'verificata' if o['piva_ok'] else 'non verificata'})"),
         f"Codice fiscale: {x.get('cf') or '-'}",
         f"Indirizzo: {x.get('indirizzo')}, {x.get('cap')} {x.get('citta')} {('(' + x['provincia'] + ')') if x.get('provincia') else ''} – {x.get('paese')}".strip(),
         f"Codice SDI: {x.get('sdi') or '-'}   PEC: {x.get('pec') or '-'}",
         f"Referente: {x.get('referente')}   Email: {x.get('email')}   Telefono: {x.get('telefono') or '-'}",
         f"Email amministrazione: {x.get('email_amm') or '-'}",
         f"Consegna: {x.get('consegna') or 'stesso indirizzo'}",
         f"Note del cliente: {x.get('note') or '-'}", "",
         f"Riferimento: {rif(o)}" + (f"   {o['link']}" if o["link"] else "") + f"   (link mandato a {o['email']})"]
    r += [f"  - {g['descrizione']}" + (f" · {g['quantita']}" if g.get("quantita") else "") + f" · {eur(g['importo'])}" for g in o["righe"]]
    r += [f"Imponibile: {eur(o['netto'])}   IVA: {eur(o['iva'])}   Totale: {eur(o['totale'])}", f"Regime IVA: {o['regime']}"]
    return r

T = {  # mail al cliente ({p} = «preventivo 123» oppure «ordine UP-0007»)
 "it": {"ls": "Conferma il tuo ordine – UltraPixel", "l": "Buongiorno,\n\nper confermare l'ordine ({p}, {n} + IVA) inserisci i dati della tua azienda e paga da questa pagina:\n\n{u}\n\nBastano due minuti: puoi pagare con carta o con bonifico anticipato. Appena riceviamo il pagamento mettiamo il lavoro in produzione.\n\nUltraPixel S.r.l.",
        "bs": "Dati per il bonifico – UltraPixel", "b": "Buongiorno,\n\ngrazie per l'ordine ({p}). Per avviare il lavoro aspettiamo il bonifico anticipato:\n\nImporto: {t}\nIntestatario: {i}\nIBAN: {iban}\n{bic}Causale: {c}\n\nAppena arriva il pagamento ti avvisiamo e mettiamo il lavoro in produzione.\nPuoi sempre pagare con carta da qui: {u}\n\nUltraPixel S.r.l.",
        "ps": "Pagamento ricevuto – UltraPixel", "pg": "Buongiorno,\n\nabbiamo ricevuto il pagamento di {t} ({p}). Grazie: l'ordine è confermato e la fattura ti arriva nei prossimi giorni.\n\nUltraPixel S.r.l."},
 "en": {"ls": "Confirm your order – UltraPixel", "l": "Hello,\n\nto confirm your order ({p}, {n} + VAT) please enter your company details and pay on this page:\n\n{u}\n\nIt takes two minutes: you can pay by card or by bank transfer in advance. As soon as we receive the payment, the job goes into production.\n\nUltraPixel S.r.l.",
        "bs": "Bank transfer details – UltraPixel", "b": "Hello,\n\nthank you for your order ({p}). We start the job as soon as we receive the advance bank transfer:\n\nAmount: {t}\nAccount holder: {i}\nIBAN: {iban}\n{bic}Reference: {c}\n\nWe will let you know as soon as the payment arrives and the job goes into production.\nYou can still pay by card here: {u}\n\nUltraPixel S.r.l.",
        "ps": "Payment received – UltraPixel", "pg": "Hello,\n\nwe have received your payment of {t} ({p}). Thank you: your order is confirmed and the invoice will follow in the next few days.\n\nUltraPixel S.r.l."},
 "fr": {"ls": "Confirmez votre commande – UltraPixel", "l": "Bonjour,\n\npour confirmer votre commande ({p}, {n} HT), saisissez les coordonnées de votre entreprise et payez sur cette page :\n\n{u}\n\nDeux minutes suffisent : vous pouvez payer par carte ou par virement anticipé. Dès réception du paiement, le travail part en production.\n\nUltraPixel S.r.l.",
        "bs": "Coordonnées pour le virement – UltraPixel", "b": "Bonjour,\n\nmerci pour votre commande ({p}). Nous lançons le travail dès réception du virement anticipé :\n\nMontant : {t}\nTitulaire : {i}\nIBAN : {iban}\n{bic}Référence : {c}\n\nNous vous prévenons dès réception du paiement et le travail part en production.\nVous pouvez toujours payer par carte ici : {u}\n\nUltraPixel S.r.l.",
        "ps": "Paiement reçu – UltraPixel", "pg": "Bonjour,\n\nnous avons bien reçu votre paiement de {t} ({p}). Merci : votre commande est confirmée et la facture vous parviendra dans les prochains jours.\n\nUltraPixel S.r.l."},
 "de": {"ls": "Bestätigen Sie Ihre Bestellung – UltraPixel", "l": "Guten Tag,\n\num Ihre Bestellung zu bestätigen ({p}, {n} zzgl. MwSt.), geben Sie bitte Ihre Firmendaten ein und zahlen Sie auf dieser Seite:\n\n{u}\n\nDas dauert zwei Minuten: Sie können mit Karte oder per Vorkasse-Überweisung zahlen. Sobald die Zahlung eingegangen ist, geht der Auftrag in Produktion.\n\nUltraPixel S.r.l.",
        "bs": "Bankverbindung für die Überweisung – UltraPixel", "b": "Guten Tag,\n\nvielen Dank für Ihre Bestellung ({p}). Wir starten den Auftrag, sobald die Vorauszahlung per Überweisung eingegangen ist:\n\nBetrag: {t}\nKontoinhaber: {i}\nIBAN: {iban}\n{bic}Verwendungszweck: {c}\n\nSobald die Zahlung eingegangen ist, informieren wir Sie und der Auftrag geht in Produktion.\nSie können weiterhin hier mit Karte zahlen: {u}\n\nUltraPixel S.r.l.",
        "ps": "Zahlung erhalten – UltraPixel", "pg": "Guten Tag,\n\nwir haben Ihre Zahlung von {t} erhalten ({p}). Vielen Dank: Ihre Bestellung ist bestätigt, die Rechnung folgt in den nächsten Tagen.\n\nUltraPixel S.r.l."},
}

def scegli_bonifico(o, base):
    b = banca()
    if not b or not o["dati"] or o["stato"] in ("pagato", "annullato"):
        return None
    with _L, _db() as c:
        c.execute("update ordine set stato='bonifico', metodo='bonifico', scelto_il=? where id=?", (time.time(), o["id"]))
    primo = o["stato"] != "bonifico"; o = per_token(o["token"])
    if primo:
        rag = o["dati"]["ragione"]
        _posta(o, notify_to(), f"Nuovo cliente, in attesa di bonifico {eur(o['totale'])} – {rag} – {rif(o)}",
               "\n".join([f"NUOVO CLIENTE – ha scelto il BONIFICO ANTICIPATO ({eur(o['totale'])}, causale «{causale(o)}»).",
                          "Il lavoro parte quando arriva il bonifico: poi segnalo come ricevuto nella pagina interna (/ordini).", ""] + scheda(o)))
        t = T[o["lingua"]]
        _posta(o, o["dati"]["email"], t["bs"],
               t["b"].format(p=rif(o, o["lingua"]), t=eur(o["totale"]), i=b["intestatario"], iban=b["iban"], bic=(f"BIC: {b['bic']}\n" if b["bic"] else ""), c=causale(o), u=f"{base}/ordine/{o['token']}"))
    return o

def segna_pagato(o, metodo, pi=""):
    """Chiude l'ordine una sola volta e avvisa amministrazione e cliente."""
    with _L, _db() as c:
        n = c.execute("update ordine set stato='pagato', metodo=?, stripe_pi=?, pagato_il=? where id=? and stato!='pagato'", (metodo, pi, time.time(), o["id"])).rowcount
    if not n:
        return False
    o = per_token(o["token"]); rag = (o["dati"] or {}).get("ragione", o["cliente"])
    come = {"carta": f"con CARTA (Stripe {pi or o['sessione'] or ''})", "bonifico": "con BONIFICO (segnato come ricevuto)"}[metodo]
    _posta(o, notify_to(), f"Pagamento ricevuto {eur(o['totale'])} – {rag} – {rif(o)}",
           "\n".join([f"NUOVO CLIENTE – PAGAMENTO RICEVUTO {come}, {time.strftime('%d/%m/%Y %H:%M', time.localtime())}.", "L'ordine è pagato al 100%: il lavoro può partire.", ""] + scheda(o)))
    if o["dati"]:
        t = T[o["lingua"]]; _posta(o, o["dati"]["email"], t["ps"], t["pg"].format(p=rif(o, o["lingua"]), t=eur(o["totale"])))
    return True

def paga_sessione(sessione, pi):
    """Chiamata dal webhook e dalla verifica Stripe: True se la sessione è di un ordine (e lo chiude)."""
    with _db() as c:
        r = c.execute("select * from ordine where sessione=?", (sessione,)).fetchone()
    if not r:
        return False
    segna_pagato(_riga(r), "carta", pi); return True


# ——— indirizzi ———
def registra(app, stripe, ip, admin_sha):
    init()
    KEY = os.environ.get("ORDINI_KEY_SHA") or admin_sha
    IPS = {}

    def lim(n=120):
        now = time.time(); a = [t for t in IPS.get(ip(), []) if now - t < 3600]
        if len(a) >= n:
            abort(429)
        IPS[ip()] = a + [now]

    def interno():
        k = request.headers.get("X-Key", "")
        if not k or hashlib.sha256(k.encode()).hexdigest() != KEY:
            lim(20); abort(404)

    def trova(t):
        lim(); o = per_token(t)
        if not o:
            abort(404)
        return o

    def pagina(nome):
        r = send_from_directory(os.path.join(HERE, "static"), nome)
        r.headers["Cache-Control"] = "no-store"; r.headers["Referrer-Policy"] = "no-referrer"; r.headers["X-Robots-Tag"] = "noindex, nofollow"
        return r

    @app.get("/ordine/<t>")
    def ordine_pagina(t):   # anche con un link sbagliato si apre la pagina, che spiega cosa fare
        lim(); return pagina("ordine.html")

    @app.get("/ordini")
    def ordini_pagina():
        return pagina("ordini.html")

    @app.get("/api/ordine/<t>")
    def ordine_leggi(t):
        return jsonify(pubblico(trova(t)))

    @app.post("/api/ordine/<t>/vies")
    def ordine_vies(t):
        trova(t); d = request.get_json(force=True, silent=True) or {}
        paese = str(d.get("paese", "")).upper()[:2]; piva = account.pulisci_piva(paese, d.get("piva"))
        if not piva:
            return jsonify(valida=None)
        v, nome, ind = account.vies(paese, piva)
        return jsonify(valida=v, ragione=nome, indirizzo=ind, piva=piva)

    @app.post("/api/ordine/<t>/dati")
    def ordine_dati(t):
        o, err, campo = salva_dati(trova(t), request.get_json(force=True, silent=True) or {})
        if err:
            return jsonify(error=err, campo=campo), 409 if err == "chiuso" else 422
        return jsonify(pubblico(o))

    @app.post("/api/ordine/<t>/bonifico")
    def ordine_bonifico(t):
        o = scegli_bonifico(trova(t), "https://" + request.host)
        return jsonify(pubblico(o)) if o else (jsonify(error="non_disponibile"), 409)

    @app.post("/api/ordine/<t>/carta")
    def ordine_carta(t):
        o = trova(t)
        if not o["dati"] or o["stato"] in ("pagato", "annullato"):
            return jsonify(error="non_disponibile"), 409
        base = "https://" + request.host
        if prova():
            return jsonify(url=f"/ordine/{t}?carta_prova=1")
        if not os.environ.get("STRIPE_SECRET_KEY"):
            return jsonify(error="non_attivo"), 503
        nome = ({"it": "Ordine", "en": "Order", "fr": "Commande", "de": "Bestellung"}[o["lingua"]] + " " + o["preventivo"] if o["auto"] else rif(o, o["lingua"]).capitalize()) + " – UltraPixel"
        try:
            s = stripe("POST", "checkout/sessions", {
                "mode": "payment", "customer_email": o["dati"]["email"], "client_reference_id": f"ordine-{o['id']}", "locale": o["lingua"],
                "success_url": f"{base}/ordine/{t}?pagato={{CHECKOUT_SESSION_ID}}", "cancel_url": f"{base}/ordine/{t}",
                "line_items[0][quantity]": 1, "line_items[0][price_data][currency]": "eur", "line_items[0][price_data][unit_amount]": int(round(o["totale"] * 100)),
                "line_items[0][price_data][product_data][name]": nome,
                "line_items[0][price_data][product_data][description]": f"{o['dati']['ragione']} · {eur(o['netto'])} + {o['regime']}"[:400],
                "payment_intent_data[description]": f"{nome} – {o['dati']['ragione']}"[:400],
                "metadata[ordine]": o["id"], "metadata[preventivo]": o["preventivo"]})
        except urllib.error.HTTPError as e:
            app.logger.error("stripe ordine: %s", e.read()[:300]); return jsonify(error="stripe"), 502
        with _L, _db() as c:
            c.execute("update ordine set sessione=? where id=?", (s["id"], o["id"]))
        return jsonify(url=s["url"])

    @app.post("/api/ordine/<t>/carta-prova")
    def ordine_carta_prova(t):   # solo sul servizio di prova: simula il ritorno da Stripe
        o = trova(t)
        if not prova() or not o["dati"] or o["stato"] == "annullato":
            abort(404)
        segna_pagato(o, "carta", "PROVA"); return jsonify(pubblico(per_token(t)))

    @app.get("/api/ordine/<t>/verifica")
    def ordine_verifica(t):
        o = trova(t); s = request.args.get("s", "")
        if o["stato"] != "pagato" and s and s == o["sessione"] and os.environ.get("STRIPE_SECRET_KEY"):
            try:
                j = stripe("GET", "checkout/sessions/" + s)
                if j.get("payment_status") == "paid":
                    segna_pagato(o, "carta", j.get("payment_intent") or "")
            except Exception as ex:
                app.logger.error("verifica ordine: %s", ex); return jsonify(error="stripe"), 502
        return jsonify(pubblico(per_token(t)))

    # ——— pagina interna ———
    @app.get("/api/ordini")
    def ordini_elenco():
        interno()
        with _db() as c:
            out = [_riga(r) for r in c.execute("select * from ordine order by creato desc limit 300")]
            posta = [dict(r) for r in c.execute("select * from posta order by t desc limit 40")] if prova() else []
        return jsonify(ordini=out, posta=posta, prova=prova(), carta=carta_attiva(), bonifico=bool(banca()), smtp=account.smtp_ok(), notify=notify_to())

    @app.post("/api/ordini")
    def ordini_crea():
        interno(); o, err = crea(request.get_json(force=True, silent=True) or {})
        if err:
            return jsonify(error=err), 422
        invia_link(o, "https://" + request.host)
        return jsonify(ordine=o, url=f"https://{request.host}/ordine/{o['token']}", inviata=account.smtp_ok())

    @app.post("/api/ordini/<t>/<azione>")
    def ordini_azione(t, azione):
        interno(); o = per_token(t)
        if not o:
            abort(404)
        if azione == "ricevuto" and o["dati"] and o["stato"] != "annullato":
            segna_pagato(o, "bonifico")
        elif azione == "annulla" and o["stato"] != "pagato":
            with _L, _db() as c:
                c.execute("update ordine set stato='annullato' where id=?", (o["id"],))
        else:
            return jsonify(error="non_disponibile"), 409
        return jsonify(ordine=per_token(t))
