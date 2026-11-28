"""UltraPixel Studio - read-only funnel report (Part 1).
Reads the account database and the saved conversations on the studio disk. Changes nothing.
Prints CSV blocks with counts, categories and dates only: no emails, names, IPs, images or label texts.
Days are Europe/Rome (CET, UTC+1 for the whole window: daylight saving ended on 25 Oct)."""
import json, os, sqlite3, statistics, sys, time
from datetime import datetime, timedelta, timezone

CET = timezone(timedelta(hours=1))
TODAY = datetime.now(CET).date()
START14 = TODAY - timedelta(days=13)
ADS = datetime(2026, 11, 23, tzinfo=CET).timestamp()          # Google Ads start = "launch" for the internal test
INTERNAL_DOMAINS = ("ultrapixel.it", "ultrapixel.fr", "ultrapixel.ch")
INTERNAL_EMAILS = ("ultrapixel.ts@gmail.com",)

SESS = os.environ.get("SESS_DIR", "")
DB = os.environ.get("ACC_DB") or (os.path.join(os.path.dirname(SESS.rstrip("/")), "account.db") if SESS else "")
out = sys.stdout

def day(t):
    return datetime.fromtimestamp(t, CET).date() if t else None

def block(name, header, rows):
    out.write(f"\n### {name}\n" + ",".join(header) + "\n")
    for r in rows:
        out.write(",".join("" if v is None else str(v) for v in r) + "\n")

def med(xs):
    return round(statistics.median(xs), 1) if xs else ""

# ---------- inventory ----------
inv = [("SESS_DIR set", bool(SESS)), ("account.db found", bool(DB and os.path.exists(DB))),
       ("timestamps", "Unix seconds (UTC); reported here in Europe/Rome")]
if not (DB and os.path.exists(DB)):
    block("inventory", ["item", "value"], inv); print("\nSTOP: account.db not found (SESS_DIR/ACC_DB)."); sys.exit()
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); c.row_factory = sqlite3.Row
for t in ("account", "codice", "token", "pagamento"):
    inv.append((f"rows in {t}", c.execute(f"select count(*) from {t}").fetchone()[0]))
cols = [r[1] for r in c.execute("pragma table_info(account)")]
inv.append(("account columns", " ".join(cols)))
acc = [dict(r) for r in c.execute("select * from account")]
pag = [dict(r) for r in c.execute("select * from pagamento")]

def internal(a):
    e = (a.get("email") or "").lower()
    return e in INTERNAL_EMAILS or e.startswith("ultrapixel.ts+") or e.split("@")[-1] in INTERNAL_DOMAINS or (a.get("creato") or 0) < ADS
INT = {a["id"] for a in acc if internal(a)}
inv.append(("accounts flagged internal (company domain or created before 23/11)", len(INT)))
inv.append(("  of which company domain", sum(1 for a in acc if (a.get("email") or "").split("@")[-1].lower() in INTERNAL_DOMAINS or (a.get("email") or "").lower() in INTERNAL_EMAILS)))

# ---------- conversations ----------
ses = []
files = [f for f in (os.listdir(SESS) if SESS and os.path.isdir(SESS) else []) if f.endswith(".json")]
for fn in files:
    p = os.path.join(SESS, fn)
    try:
        s = json.load(open(p))
    except Exception:
        continue
    ts = sorted(v.get("t", 0) for v in (s.get("proposte") or {}).values() if v.get("t"))
    rounds = []
    for t in ts:                                  # one round = proposals drawn within 3 minutes of each other
        if not rounds or t - rounds[-1][-1] > 180:
            rounds.append([t])
        else:
            rounds[-1].append(t)
    text = upload = 0
    for m in s.get("messages", []):
        if m.get("role") != "user" or not isinstance(m.get("content"), list):
            continue
        for b in m["content"]:
            if b.get("type") == "image":
                upload = 1
            if b.get("type") == "text" and not str(b.get("text", "")).startswith("("):
                text = 1
    first = ts[0] if ts else (s.get("t") or os.path.getmtime(p))
    ses.append({"acc": s.get("acc"), "first": first, "last": max(ts[-1] if ts else 0, s.get("t") or 0, os.path.getmtime(p)),
                "rounds": [r[0] for r in rounds], "text": text, "upload": upload, "logo": 1 if s.get("logo") else 0,
                "prodotto": s.get("prodotto") or "", "inviate": s.get("inviate", 0), "turni": s.get("turni", 0)})
inv.append(("saved conversations (kept 30 days)", len(ses)))
inv.append(("conversations without account", sum(1 for s in ses if not s["acc"])))
if ses:
    inv.append(("oldest conversation (Rome)", day(min(s["first"] for s in ses))))
block("inventory", ["item", "value"], inv)
block("not_recorded", ["step_or_field", "why"], [
    ("studio opened", "no access log and no studio event in the cookieless stats; Render keeps only request totals per status code"),
    ("description started (not sent)", "text stays in the browser until sign-in"),
    ("use without an account", "chat refuses without account (REQUIRE_ACCOUNT); no anonymous record"),
    ("failed generations / uploads", "errors go only to the server log, nothing stored"),
    ("checkout cancelled", "payment row stays 'aperto'; cancel is not distinguished from abandon"),
    ("gbraid / wbraid", "only gclid is stored, and only with marketing consent"),
    ("visit source per session", "source is stored only on the account, at email entry")])

# ---------- funnel ----------
def funnel(keep):
    A = [a for a in acc if keep(a["id"])]; S = [s for s in ses if keep(s["acc"])]; P = [p for p in pag if keep(p["account"])]
    rows = {}
    def add(d, k, n=1):
        if d:
            rows.setdefault(d, {}).setdefault(k, 0); rows[d][k] += n
    for a in A:
        add(day(a.get("creato")), "1_email_entered")
        add(day(a.get("verificato")), "2_code_verified_signup")
        add(day(a.get("design_data")), "6_design_selected_last_per_account")
        if a.get("ragione") and a.get("piva"):
            pass
    for s in S:
        add(day(s["first"]), "3_conversation_started")
        if s["text"]: add(day(s["first"]), "3a_description_sent")
        if s["upload"]: add(day(s["first"]), "4_photo_logo_sketch_uploaded")
        for r in s["rounds"]:
            add(day(r), "5_proposal_rounds")
        if s["inviate"]: add(day(s["last"]), "6b_conversations_with_design_sent")
    ppl = {}
    for s in S:
        for r in s["rounds"]:
            ppl.setdefault(day(r), set()).add(s["acc"])
    for d, v in ppl.items():
        add(d, "5b_people_with_proposals", len(v))
    for p in P:
        add(day(p.get("creato")), "7_checkout_started")
        if p.get("stato") == "pagato":
            add(day(p.get("pagato")), "8_payments_completed"); add(day(p.get("pagato")), "8b_paid_net_eur", p.get("netto") or 0)
    keys = sorted({k for v in rows.values() for k in v})
    return rows, keys

for label, keep in (("all", lambda i: True), ("without_internal", lambda i: i not in INT)):
    rows, keys = funnel(keep)
    keys = keys or ["1_email_entered"]
    block(f"funnel_daily_{label} (last 14 days, Rome)", ["date"] + keys,
          [[str(d)] + [rows.get(d, {}).get(k, 0) for k in keys] for d in (START14 + timedelta(n) for n in range(14))])
    tot = {k: sum(v.get(k, 0) for d, v in rows.items() if d and d >= day(ADS)) for k in keys}
    if "5b_people_with_proposals" in tot:   # distinct people over the whole period, not the sum of days
        tot["5b_people_with_proposals"] = len({s["acc"] for s in ses if keep(s["acc"]) for r in s["rounds"] if r >= ADS})
    block(f"funnel_totals_since_23nov_{label}", ["step", "count", "pct_of_previous"], [])
    prev = None
    for k in keys:
        pct = f"{100*tot[k]/prev:.0f}%" if prev else ""
        out.write(f"{k},{tot[k]},{pct}\n")
        if not k.startswith(("5_", "6b", "8b")):
            prev = tot[k] or None

# ---------- behaviour (accounts created since 23/11, external) ----------
EXT = [a for a in acc if a["id"] not in INT]
by_acc = {}
for s in ses:
    by_acc.setdefault(s["acc"], []).append(s)
gir = [a.get("giri_usati") or 0 for a in EXT if a.get("verificato")]
first_r = {a["id"]: min((r for s in by_acc.get(a["id"], []) for r in s["rounds"]), default=None) for a in EXT}
beh = [("verified accounts", len(gir)), ("rounds per verified account: median", med(gir)), ("rounds per verified account: max", max(gir) if gir else ""),
       ("verified, 0 rounds", sum(1 for g in gir if g == 0)), ("left after first result (1 round, no design chosen)", sum(1 for a in EXT if (a.get("giri_usati") or 0) == 1 and not a.get("design_scelto"))),
       ("email entered, code never confirmed", sum(1 for a in EXT if not a.get("verificato"))),
       ("minutes email -> code confirmed: median", med([(a["verificato"] - a["creato"]) / 60 for a in EXT if a.get("verificato") and a.get("creato")])),
       ("minutes sign-up -> first proposals: median", med([(first_r[a["id"]] - a["verificato"]) / 60 for a in EXT if a.get("verificato") and first_r.get(a["id"])])),
       ("company details completed", sum(1 for a in EXT if a.get("ragione") and a.get("piva"))),
       ("came back on another day", sum(1 for a in EXT if len({day(r) for s in by_acc.get(a["id"], []) for r in s["rounds"]} | ({day(a["verificato"])} if a.get("verificato") else set())) > 1))]
block("behaviour_external", ["measure", "value"], beh)
block("product_types_external_conversations", ["type", "conversations"],
      sorted(((k or "not classified"), sum(1 for s in ses if s["acc"] not in INT and s["prodotto"] == k)) for k in {s["prodotto"] for s in ses if s["acc"] not in INT}))
block("language_external_accounts", ["lang", "accounts"], sorted((k or "-", sum(1 for a in EXT if (a.get("lingua") or "") == k)) for k in {a.get("lingua") or "" for a in EXT}))
block("country_external_accounts", ["country", "accounts"], sorted((k or "-", sum(1 for a in EXT if (a.get("paese") or "") == k)) for k in {a.get("paese") or "" for a in EXT}))

# ---------- sources ----------
def source(a):
    u = (a.get("utm_source") or "").lower(); r = (a.get("referrer") or "").lower()
    if a.get("gclid") or u in ("google", "googleads", "adwords") or "gclid=" in (a.get("landing_page") or ""):
        return "google_ads_marker"
    if "chatgpt" in u or "chatgpt.com" in r or "openai" in r:
        return "chatgpt"
    if "ultrapixel.it" in r or "ultrapixel.fr" in r:
        return "ultrapixel_site"
    if r:
        return "other_referrer"
    return "direct_or_unknown"
src = {}
for a in acc:
    if (a.get("creato") or 0) < ADS:
        continue
    k = ("internal" if a["id"] in INT else "external", source(a))
    v = src.setdefault(k, [0, 0, 0, 0])
    v[0] += 1; v[1] += 1 if a.get("verificato") else 0; v[2] += 1 if (a.get("giri_usati") or 0) > 0 else 0; v[3] += 1 if a.get("design_scelto") else 0
block("sources_accounts_since_23nov", ["group", "source", "email_entered", "verified", "generated", "design_selected"], [list(k) + v for k, v in sorted(src.items())])

# ---------- payments ----------
block("payments", ["state", "rounds_in_pack", "net_eur", "total_eur", "count", "internal"],
      sorted((p.get("stato"), p.get("giri"), p.get("netto"), p.get("totale"), 1, "yes" if p["account"] in INT else "no") for p in pag))
# ---------- step log (from the studio-onboarding update on; one row per step, random visit id, no IP) ----------
if c.execute("select count(*) from sqlite_master where name='evento'").fetchone()[0]:
    EV = ("aperto", "descrizione", "upload", "proposte_anonime", "limite_anonimo", "email", "verificato", "proposte", "scelta", "inviata", "grazie", "errore_generazione")
    rows = [dict(r) for r in c.execute("select * from evento")]
    by = {}
    for r in rows:
        d = day(r["t"]); by.setdefault(d, {}).setdefault(r["e"], set()).add(r["v"] or ("row%f" % r["t"]))
    block("steps_daily_distinct_visits (Rome)", ["date"] + list(EV),
          [[str(d)] + [len(by.get(d, {}).get(e, ())) for e in EV] for d in sorted(k for k in by if k)])
    src = {}
    for r in rows:
        if r["e"] == "aperto":
            src.setdefault(r["src"] or "unknown", set()).add(r["v"])
    went = {e: {r["v"] for r in rows if r["e"] == e} for e in ("proposte_anonime", "verificato", "scelta")}
    block("steps_by_source", ["source", "opened", "saw_proposals", "signed_up", "asked_price"],
          sorted([k, len(v), len(v & went["proposte_anonime"]), len(v & went["verificato"]), len(v & went["scelta"])] for k, v in src.items()))
else:
    block("steps_daily_distinct_visits", ["note"], [["step log not present yet (studio-onboarding update not deployed)"]])
print("\nEND - counts only, nothing was changed.")
