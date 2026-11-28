"""Account aziendali per lo studio: registrazione con dati di fatturazione, accesso con codice via mail, conteggio dei giri.

- I dati stanno in SQLite sul disco di Render (ACC_DB, di default accanto alle sessioni: /data/account.db).
- Accesso senza password: si riceve un codice di 6 cifre via mail (SMTP_*). Senza SMTP configurato il codice
  viene restituito alla pagina ("modalità prova"): da usare solo finché lo studio con account è sulla pagina /prova.
- Partita IVA UE verificata con VIES (registro europeo): se valida, ragione sociale e indirizzo vengono dal registro.
"""
import hashlib, json, os, re, secrets, smtplib, sqlite3, threading, time, urllib.request
from email.message import EmailMessage

_SESS = os.environ.get("SESS_DIR", "")
DB = os.environ.get("ACC_DB") or (os.path.join(os.path.dirname(_SESS.rstrip("/")), "account.db") if _SESS else os.path.join(os.path.dirname(__file__), "account.db"))
GIRI_GRATIS = int(os.environ.get("GIRI_GRATIS", "2"))
UE = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK", "XI"}
_L = threading.Lock()

def _db():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row
    return c

def init():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    with _L, _db() as c:
        c.executescript("""
        create table if not exists account(id integer primary key, email text unique not null, referente text, ragione text, piva text, paese text,
          indirizzo text, cap text, citta text, sdi text, pec text, telefono text, piva_ok integer default 0, vies text,
          creato real, verificato real, giri_usati integer default 0, giri_extra integer default 0, ultimo real, lingua text);
        create table if not exists codice(email text primary key, h text, scade real, tentativi integer default 0, inviati text);
        create table if not exists token(h text primary key, account integer, creato real, visto real);
        create table if not exists evento(t real, v text, e text, lg text, src text, ads integer default 0);
        create index if not exists evento_t on evento(t);
        create table if not exists pagamento(id integer primary key, account integer, sessione text unique, netto real, iva real, totale real,
          regime text, giri integer, stato text, creato real, pagato real, stripe_pi text);
        """)
        # tracciamento (Google Ads): da dove arriva l'account, cosa sceglie, quanto ordina. gclid solo con consenso marketing.
        for col in ("metodo text", "gclid text", "landing_page text", "utm_source text", "utm_medium text", "utm_campaign text", "referrer text",
                    "design_scelto text", "design_data real", "ordine_stampa text", "ordine_valore real", "ordine_data text"):
            try:
                c.execute("alter table account add column " + col)
            except sqlite3.OperationalError:
                pass   # già presente
    pulisci()

def pulisci(giorni=730):
    """Privacy: account non usati da 24 mesi cancellati, con codici e accessi scaduti."""
    lim = time.time() - giorni * 86400
    with _L, _db() as c:
        ids = [r[0] for r in c.execute("select id from account where coalesce(ultimo, creato) < ?", (lim,))]
        for i in ids:
            c.execute("delete from token where account=?", (i,)); c.execute("delete from account where id=?", (i,))
        c.execute("delete from token where creato < ?", (time.time() - 180 * 86400,)); c.execute("delete from codice where scade < ?", (time.time() - 86400,))
        return len(ids)

def _h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def pulisci_piva(paese, piva):
    p = re.sub(r"[^A-Za-z0-9]", "", piva or "").upper()
    if p[:2] == paese or (paese == "EL" and p[:2] == "GR"):
        p = p[2:]
    return p

def vies(paese, piva):
    """(valida: True/False/None se il registro non risponde, ragione, indirizzo)"""
    if paese not in UE:
        return None, "", ""
    try:
        with urllib.request.urlopen(f"https://ec.europa.eu/taxation_customs/vies/rest-api/ms/{paese}/vat/{piva}", timeout=12) as r:
            j = json.load(r)
        if j.get("userError") not in ("VALID", "INVALID"):
            return None, "", ""
        nome = (j.get("name") or "").strip(); ind = (j.get("address") or "").strip()
        return bool(j.get("isValid")), ("" if nome in ("---", "") else nome), ("" if ind in ("---", "") else re.sub(r"\s*\n\s*", ", ", ind).strip(", "))
    except Exception:
        return None, "", ""

def smtp_ok():
    return bool(os.environ.get("SMTP_HOST") and os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASS"))

def invia_mail(a, oggetto, testo, rispondi_a=None):
    mitt = os.environ.get("SMTP_FROM") or os.environ["SMTP_USER"]
    if "@" not in mitt:   # solo il nome: aggiungiamo l'indirizzo della casella
        mitt = f'{mitt} <{os.environ["SMTP_USER"]}>'
    elif "<" not in mitt and " " in mitt.strip():   # "Nome indirizzo@…" senza parentesi
        nome, ind = mitt.strip().rsplit(" ", 1); mitt = f"{nome} <{ind}>"
    m = EmailMessage(); m["From"] = mitt; m["To"] = a; m["Subject"] = oggetto; m.set_content(testo)
    if rispondi_a:
        m["Reply-To"] = rispondi_a
    porta = int(os.environ.get("SMTP_PORT", "465"))
    if porta == 465:
        s = smtplib.SMTP_SSL(os.environ["SMTP_HOST"], porta, timeout=20)
    else:
        s = smtplib.SMTP(os.environ["SMTP_HOST"], porta, timeout=20); s.starttls()
    with s:
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"]); s.send_message(m)

OGG = {"it": "Il tuo codice per UltraPixel Studio", "en": "Your UltraPixel Studio code", "fr": "Votre code UltraPixel Studio", "de": "Ihr Code für UltraPixel Studio"}
TXT = {"it": "Ciao,\n\nil tuo codice di accesso a UltraPixel Studio è: {c}\n\nVale 15 minuti. Se non l'hai chiesto tu, ignora questa mail.\n\nUltraPixel Studio – Disegna la tua etichetta\nhttps://studio.ultrapixel.it/it/",
       "en": "Hello,\n\nyour UltraPixel Studio access code is: {c}\n\nIt is valid for 15 minutes. If you did not request it, please ignore this email.\n\nUltraPixel Studio – Design your label\nhttps://studio.ultrapixel.it/en/",
       "fr": "Bonjour,\n\nvotre code d'accès à UltraPixel Studio est : {c}\n\nIl est valable 15 minutes. Si vous ne l'avez pas demandé, ignorez cet e-mail.\n\nUltraPixel Studio – Dessinez votre étiquette\nhttps://studio.ultrapixel.it/fr/",
       "de": "Hallo,\n\nIhr Zugangscode für UltraPixel Studio lautet: {c}\n\nEr ist 15 Minuten gültig. Falls Sie ihn nicht angefordert haben, ignorieren Sie diese E-Mail.\n\nUltraPixel Studio – Gestalten Sie Ihr Etikett\nhttps://studio.ultrapixel.it/de/"}

def manda_codice(email, lingua):
    """Crea e invia il codice. Restituisce (ok, codice_se_modalita_prova, errore)."""
    now = time.time()
    with _L, _db() as c:
        r = c.execute("select inviati from codice where email=?", (email,)).fetchone()
        inv = [t for t in json.loads(r["inviati"] or "[]") if now - t < 3600] if r else []
        if len(inv) >= 5:
            return False, None, "troppi"
        cod = f"{secrets.randbelow(10**6):06d}"
        c.execute("insert or replace into codice(email,h,scade,tentativi,inviati) values(?,?,?,0,?)", (email, _h(email + cod), now + 900, json.dumps(inv + [now])))
    if not smtp_ok():
        return True, cod, None
    try:
        invia_mail(email, OGG.get(lingua, OGG["en"]), TXT.get(lingua, TXT["en"]).format(c=cod))
        return True, None, None
    except Exception as ex:
        return False, None, "mail: " + str(ex)[:120]

def verifica_codice(email, cod):
    now = time.time()
    with _L, _db() as c:
        r = c.execute("select * from codice where email=?", (email,)).fetchone()
        if not r or r["scade"] < now or r["tentativi"] >= 6:
            return None, False
        if r["h"] != _h(email + re.sub(r"\D", "", cod or "")):
            c.execute("update codice set tentativi=tentativi+1 where email=?", (email,)); return None, False
        c.execute("delete from codice where email=?", (email,))
        if not c.execute("select id from account where email=?", (email,)).fetchone():
            return None, False
        a = c.execute("select id, verificato from account where email=?", (email,)).fetchone()
        nuovo = not a["verificato"]
        c.execute("update account set verificato=coalesce(verificato,?), ultimo=? where id=?", (now, now, a["id"]))
        t = secrets.token_hex(24); c.execute("insert into token(h,account,creato,visto) values(?,?,?,?)", (_h(t), a["id"], now, now))
        return t, nuovo

def da_token(t):
    if not t or len(t) > 100:
        return None
    with _L, _db() as c:
        r = c.execute("select a.* from token t join account a on a.id=t.account where t.h=? and t.creato>?", (_h(t), time.time() - 180 * 86400)).fetchone()
        return dict(r) if r else None

def esci(t):
    with _L, _db() as c:
        c.execute("delete from token where h=?", (_h(t or ""),))

def per_email(email):
    with _L, _db() as c:
        r = c.execute("select * from account where email=?", (email,)).fetchone()
        return dict(r) if r else None

def salva(d):
    """Crea o aggiorna (se non ancora verificato) l'account. d già validato."""
    with _L, _db() as c:
        r = c.execute("select id, verificato from account where email=?", (d["email"],)).fetchone()
        campi = ["referente", "ragione", "piva", "paese", "indirizzo", "cap", "citta", "sdi", "pec", "telefono", "piva_ok", "vies", "lingua"]
        campi += [k for k in TRACCIA if d.get(k)]   # provenienza: solo se c'è, e mai sovrascritta da una registrazione successiva vuota
        if r and r["verificato"]:
            return r["id"], False   # esiste già: si entra col codice, i dati non si sovrascrivono da qui
        if r:
            c.execute("update account set " + ",".join(f"{k}=?" for k in campi) + " where id=?", [d.get(k) for k in campi] + [r["id"]]); return r["id"], True
        cur = c.execute("insert into account(email," + ",".join(campi) + ",creato) values(?," + ",".join("?" * len(campi)) + ",?)", [d["email"]] + [d.get(k) for k in campi] + [time.time()])
        return cur.lastrowid, True

TRACCIA = ("metodo", "gclid", "landing_page", "utm_source", "utm_medium", "utm_campaign", "referrer")


def giri(a):
    """(usati, disponibili totali)"""
    return a.get("giri_usati") or 0, GIRI_GRATIS + (a.get("giri_extra") or 0)

def conta_giro(aid):
    with _L, _db() as c:
        c.execute("update account set giri_usati=giri_usati+1, ultimo=? where id=?", (time.time(), aid))

def aggiungi_giri(email, n):
    with _L, _db() as c:
        c.execute("update account set giri_extra=giri_extra+? where email=?", (int(n), email))
        r = c.execute("select * from account where email=?", (email,)).fetchone()
        return dict(r) if r else None

def elenco():
    with _L, _db() as c:
        return [dict(r) for r in c.execute("select * from account order by creato desc limit 300")]

def pubblico(a):
    u, tot = giri(a)
    return {"email": a["email"], "ragione": a["ragione"], "referente": a["referente"], "paese": a["paese"], "piva": a["piva"],
            "giri_usati": u, "giri_totali": tot, "giri_gratis": GIRI_GRATIS, "giri_rimasti": max(0, tot - u), "offerta": offerta(a), "pagamenti": bool(os.environ.get("STRIPE_SECRET_KEY")),
            "completo": completo(a), "dati": {k: a.get(k) or "" for k in ("referente", "ragione", "piva", "paese", "indirizzo", "cap", "citta", "sdi", "pec", "telefono")}}

def completo(a):
    """Dati aziendali sufficienti per preventivo e fattura."""
    return bool(a.get("ragione") and a.get("piva") and a.get("paese") and a.get("referente") and (a.get("indirizzo") or a.get("citta")))


# ——— pagamenti dello sblocco giri (Stripe Checkout) ———
PREZZO = float(os.environ.get("PREZZO_GIRI", "39"))
PACCHETTO = int(os.environ.get("GIRI_PACCHETTO", "10"))

def regime_iva(a):
    """(aliquota, descrizione per la fattura). Vendita solo ad aziende."""
    p = (a.get("paese") or "").upper()
    if p == "IT" or (p in UE and not a.get("piva_ok")):
        return .22, "IVA 22%" + ("" if p == "IT" else " (P.IVA UE non verificata in VIES)")
    if p in UE:
        return 0.0, "Operazione non soggetta, inversione contabile (art. 7-ter DPR 633/72, art. 196 Dir. 2006/112/CE)"
    return 0.0, "Operazione non soggetta (art. 7-ter DPR 633/72, cliente extra UE)"

def offerta(a):
    al, reg = regime_iva(a); iva = round(PREZZO * al, 2)
    return {"netto": PREZZO, "iva": iva, "totale": round(PREZZO + iva, 2), "aliquota": al, "regime": reg, "giri": PACCHETTO}

def pagamento_nuovo(aid, sessione, o):
    with _L, _db() as c:
        c.execute("insert into pagamento(account,sessione,netto,iva,totale,regime,giri,stato,creato) values(?,?,?,?,?,?,?,?,?)",
                  (aid, sessione, o["netto"], o["iva"], o["totale"], o["regime"], o["giri"], "aperto", time.time()))

def pagamento_chiudi(sessione, pi):
    """Segna il pagamento come pagato e accredita i giri una sola volta. Restituisce (pagamento, account) se appena accreditato."""
    with _L, _db() as c:
        r = c.execute("select * from pagamento where sessione=?", (sessione,)).fetchone()
        if not r or r["stato"] == "pagato":
            return None, None
        c.execute("update pagamento set stato='pagato', pagato=?, stripe_pi=? where id=?", (time.time(), pi, r["id"]))
        c.execute("update account set giri_extra=giri_extra+? where id=?", (r["giri"], r["account"]))
        a = c.execute("select * from account where id=?", (r["account"],)).fetchone()
        return dict(r), dict(a)

def correggi(email, campi):
    ok = {k: v for k, v in campi.items() if k in ("referente", "ragione", "piva", "paese", "indirizzo", "cap", "citta", "sdi", "pec", "telefono", "piva_ok",
                                                   "design_scelto", "design_data", "ordine_stampa", "ordine_valore", "ordine_data")}
    with _L, _db() as c:
        if ok:
            c.execute("update account set " + ",".join(f"{k}=?" for k in ok) + " where email=?", list(ok.values()) + [email])
        r = c.execute("select * from account where email=?", (email,)).fetchone()
        return dict(r) if r else None


def pagamento_per_sessione(sessione):
    with _L, _db() as c:
        r = c.execute("select * from pagamento where sessione=?", (sessione,)).fetchone()
        return dict(r) if r else None

def id_transazione(pg):
    """Identificativo unico del pagamento, lo stesso per Google Ads e per la fattura: UP-<anno>-<numero>."""
    return f"UP-{time.strftime('%Y', time.localtime(pg.get('pagato') or pg.get('creato') or time.time()))}-{int(pg['id']):06d}"

CSV = ["email", "metodo", "creato", "lingua", "paese", "ragione", "gclid", "landing_page", "utm_source", "utm_medium", "utm_campaign", "referrer",
       "giri_usati", "giri_extra", "design_scelto", "design_data", "pacchetti_pagati", "pagato_netto_eur", "transazioni", "ordine_stampa", "ordine_valore", "ordine_data"]

def esporta_csv():
    """Un record per utente (sezione 3.6): provenienza, giri, design scelto, pacchetti pagati, ordine di stampa confermato."""
    import csv, io
    data = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else ""
    with _L, _db() as c:
        acc = [dict(r) for r in c.execute("select * from account order by creato")]
        pag = [dict(r) for r in c.execute("select * from pagamento where stato='pagato'")]
    out = io.StringIO(); w = csv.writer(out); w.writerow(CSV)
    for a in acc:
        mie = [p for p in pag if p["account"] == a["id"]]
        r = dict(a, creato=data(a.get("creato")), design_data=data(a.get("design_data")), pacchetti_pagati=len(mie),
                 pagato_netto_eur=f"{sum(p['netto'] or 0 for p in mie):.2f}", transazioni=" ".join(id_transazione(p) for p in mie))
        w.writerow(["" if r.get(k) is None else r.get(k) for k in CSV])
    return "\ufeff" + out.getvalue()


# ——— passi del percorso nello studio: un evento per riga, con un id di visita casuale (sessionStorage del browser) ———
# niente IP, niente email, niente testi: servono solo a contare quanti arrivano a ogni passo e da dove.
EVENTI = ("aperto", "descrizione", "upload", "proposte_anonime", "proposte", "limite_anonimo", "errore_generazione",
          "email", "verificato", "scelta", "inviata", "grazie")

def evento(v, e, lg=None, src=None, ads=0):
    if e not in EVENTI:
        return
    v = re.sub(r"[^0-9a-f]", "", str(v or ""))[:32] or None
    lg = lg if lg in ("it", "en", "fr", "de") else None
    with _L, _db() as c:
        c.execute("insert into evento(t,v,e,lg,src,ads) values(?,?,?,?,?,?)", (time.time(), v, e, lg, (src or None) and str(src)[:40], 1 if ads else 0))

BENV_OGG = {"it": "Benvenuto in UltraPixel Studio", "en": "Welcome to UltraPixel Studio", "fr": "Bienvenue dans UltraPixel Studio", "de": "Willkommen bei UltraPixel Studio"}
BENV_TXT = {
    "it": "Ciao,\n\nil tuo accesso a UltraPixel Studio è attivo: hai {n} giri gratuiti per modificare le proposte o chiederne di nuove.\n\n"
          "Quando una proposta ti convince, premi «Scelgo questa»: entro un giorno lavorativo ti mandiamo il prezzo e la bozza di stampa da approvare. Senza la tua approvazione non stampiamo nulla.\n\n"
          "Torna al tuo progetto: {url}\n\nDomande? Rispondi a questa mail o scrivi a info@ultrapixel.it – tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste)",
    "en": "Hello,\n\nyour UltraPixel Studio access is active: you have {n} free rounds to change the proposals or ask for new ones.\n\n"
          "When a proposal convinces you, press “I choose this”: within one working day we send you the price and the print proof to approve. Nothing is printed without your approval.\n\n"
          "Back to your project: {url}\n\nQuestions? Reply to this email or write to info@ultrapixel.it – tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste, Italy)",
    "fr": "Bonjour,\n\nvotre accès à UltraPixel Studio est actif : vous avez {n} tours gratuits pour modifier les propositions ou en demander de nouvelles.\n\n"
          "Quand une proposition vous convainc, cliquez sur « Je choisis celle-ci » : sous un jour ouvré, nous vous envoyons le prix et le BAT à valider. Rien n'est imprimé sans votre accord.\n\n"
          "Retour à votre projet : {url}\n\nDes questions ? Répondez à cet e-mail ou écrivez à info@ultrapixel.it – tél. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste, Italie)",
    "de": "Hallo,\n\nIhr Zugang zu UltraPixel Studio ist aktiv: Sie haben {n} kostenlose Runden, um die Vorschläge zu ändern oder neue anzufordern.\n\n"
          "Wenn Sie ein Vorschlag überzeugt, klicken Sie auf „Diesen wähle ich“: Innerhalb eines Werktags senden wir Ihnen Preis und Druckproof zur Freigabe. Ohne Ihre Freigabe wird nichts gedruckt.\n\n"
          "Zurück zu Ihrem Projekt: {url}\n\nFragen? Antworten Sie auf diese E-Mail oder schreiben Sie an info@ultrapixel.it – Tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Triest, Italien)"}

RIC_OGG = {"it": "Richiesta ricevuta – UltraPixel Studio", "en": "Request received – UltraPixel Studio", "fr": "Demande reçue – UltraPixel Studio", "de": "Anfrage erhalten – UltraPixel Studio"}
RIC_TXT = {
    "it": "Ciao {nome},\n\nabbiamo ricevuto la tua richiesta per la proposta «{p}» ({q} etichette).\n\n"
          "Cosa succede adesso: il nostro grafico controlla il file e prepara la bozza di stampa. Entro un giorno lavorativo ti mandiamo per email il prezzo e la bozza da approvare. Senza la tua approvazione non stampiamo nulla.\n\n"
          "Domande o modifiche? Rispondi a questa mail o scrivi a info@ultrapixel.it – tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste)",
    "en": "Hello {nome},\n\nwe have received your request for the proposal “{p}” ({q} labels).\n\n"
          "What happens now: our designer checks the file and prepares the print proof. Within one working day we email you the price and the proof to approve. Nothing is printed without your approval.\n\n"
          "Questions or changes? Reply to this email or write to info@ultrapixel.it – tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste, Italy)",
    "fr": "Bonjour {nome},\n\nnous avons bien reçu votre demande pour la proposition « {p} » ({q} étiquettes).\n\n"
          "La suite : notre graphiste vérifie le fichier et prépare le BAT. Sous un jour ouvré, nous vous envoyons par e-mail le prix et le BAT à valider. Rien n'est imprimé sans votre accord.\n\n"
          "Des questions ou des modifications ? Répondez à cet e-mail ou écrivez à info@ultrapixel.it – tél. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Trieste, Italie)",
    "de": "Hallo {nome},\n\nwir haben Ihre Anfrage für den Vorschlag „{p}“ ({q} Etiketten) erhalten.\n\n"
          "Wie es weitergeht: Unser Grafiker prüft die Datei und erstellt den Druckproof. Innerhalb eines Werktags senden wir Ihnen per E-Mail Preis und Proof zur Freigabe. Ohne Ihre Freigabe wird nichts gedruckt.\n\n"
          "Fragen oder Änderungen? Antworten Sie auf diese E-Mail oder schreiben Sie an info@ultrapixel.it – Tel. +39 040 817222\n\nUltraPixel Srl – San Dorligo della Valle (Triest, Italien)"}
