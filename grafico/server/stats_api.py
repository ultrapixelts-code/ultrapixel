"""Studio totals for UltraPixel's private statistics page (ultrapixel.it). Read-only, totals only.

GET /api/stats/totali?from=YYYY-MM-DD&to=YYYY-MM-DD&exclude_own=1   header X-Stats-Key: <key>
- Answers only when STATS_KEY_SHA (sha256 of the key) is set on Render and the key matches; otherwise 404.
- Opens account.db with mode=ro and reads the saved conversations without changing them.
- Returns counts, categories and dates only: no email, name, company, IP, image, message or label text.
"""
import hashlib, hmac, json, os, sqlite3
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from flask import Blueprint, abort, jsonify, request

bp = Blueprint("stats_api", __name__)
ROME = ZoneInfo("Europe/Rome")
OWN_DOMAINS = ("ultrapixel.it", "ultrapixel.fr", "ultrapixel.ch")
OWN_EMAILS = ("ultrapixel.ts@gmail.com",)
NR = "not recorded"
PRODUCTS = {"wine": "Wine", "spirits": "Spirits", "beer": "Beer", "food": "Food", "cosmetics": "Cosmetics", "supplements": "Supplements", "other": "Other"}


def _db_path():
    sess = os.environ.get("SESS_DIR", "")
    return os.environ.get("ACC_DB") or (os.path.join(os.path.dirname(sess.rstrip("/")), "account.db") if sess else os.path.join(os.path.dirname(__file__), "account.db"))


def _day(t):
    return datetime.fromtimestamp(t, ROME).date().isoformat() if t else None


def _own(email):
    e = (email or "").lower()
    return e in OWN_EMAILS or e.startswith("ultrapixel.ts+") or e.split("@")[-1] in OWN_DOMAINS


def _src(s):
    s = s or "direct"
    return {"ultrapixel_site": "Main site (ultrapixel.it / .fr)", "google_ads": "Google Ads", "direct": "Direct", "chatgpt": "ChatGPT"}.get(s) or (
        "Campaign: " + s[4:] if s.startswith("utm:") else "Site: " + s[4:] if s.startswith("ref:") else s)


def _tbl(i, title, head, rows, note=""):
    return {"id": i, "title": title, "head": head, "rows": rows, "note": note}


def totals(d0, d1, exclude_own):
    lo = datetime.combine(d0, datetime.min.time(), ROME).timestamp()
    hi = datetime.combine(d1 + timedelta(days=1), datetime.min.time(), ROME).timestamp()
    days = [(d0 + timedelta(n)).isoformat() for n in range((d1 - d0).days + 1)]
    path = _db_path()
    if not os.path.exists(path):
        return {"error": "studio database not found"}
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    have = {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
    acc = {r["id"]: dict(r) for r in c.execute("select id, email, creato, verificato, design_data from account")}
    own = {i for i, a in acc.items() if _own(a["email"])}
    keep = (lambda i: i not in own) if exclude_own else (lambda i: True)
    pag = [dict(r) for r in c.execute("select account, stato, creato, pagato from pagamento") if keep(r["account"])]
    ev = [dict(r) for r in c.execute("select t, v, e, src from evento where t >= ? and t < ?", (lo, hi))] if "evento" in have else []
    log_start = c.execute("select min(t) from evento").fetchone()[0] if "evento" in have else None
    c.close()
    log_day = _day(log_start) if log_start else None

    # conversations on the studio disk (kept 30 days): product category and proposal rounds
    sess_dir = os.environ.get("SESS_DIR", "")
    conv = []
    for fn in (os.listdir(sess_dir) if sess_dir and os.path.isdir(sess_dir) else []):
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(sess_dir, fn)) as f:
                s = json.load(f)
        except Exception:
            continue
        if s.get("acc") and not keep(s["acc"]):
            continue
        ts = sorted(v.get("t", 0) for v in (s.get("proposte") or {}).values() if v.get("t"))
        rounds = []
        for t in ts:
            if not rounds or t - rounds[-1] > 180:
                rounds.append(t)
        first = ts[0] if ts else s.get("t")
        conv.append({"first": first, "rounds": rounds, "prodotto": s.get("prodotto") or ""})

    def visits(step, d=None):
        """distinct browser visits that reached a step (rows without a visit id count one each)"""
        rows = [e for e in ev if e["e"] in step and (d is None or _day(e["t"]) == d)]
        return len({e["v"] for e in rows if e["v"]}) + sum(1 for e in rows if not e["v"])

    def logged(d):
        return log_day is not None and d >= log_day

    signups = [a for i, a in acc.items() if keep(i) and a["verificato"] and lo <= a["verificato"] < hi]
    designs = [a for i, a in acc.items() if keep(i) and a["design_data"] and lo <= a["design_data"] < hi]
    checkouts = [p for p in pag if p["creato"] and lo <= p["creato"] < hi]
    paid = [p for p in pag if p["stato"] == "pagato" and p["pagato"] and lo <= p["pagato"] < hi]
    full_log = log_day is not None and log_day <= d0.isoformat()
    part = "" if full_log else (" (from " + log_day + ")" if log_day and log_day <= d1.isoformat() else None)

    def ev_step(step):
        if part is None:
            return NR
        return visits(step)

    steps = [("Opened the studio", ev_step({"aperto"})), ("Description started", ev_step({"descrizione"})),
             ("File uploaded (photo, logo or sketch)", ev_step({"upload"})), ("Proposals generated", ev_step({"proposte", "proposte_anonime"})),
             ("Design selected", ev_step({"scelta"}) if part is not None else len(designs)),
             ("Account created (email code verified)", len(signups)), ("Checkout started", len(checkouts)), ("Payment completed", len(paid))]
    funnel, prev = [], None
    for name, n in steps:
        pct = "" if n == NR or prev in (None, NR) or not prev else f"{100 * n / prev:.0f}%"
        funnel.append([name, n, pct or "–"])
        prev = n
    notes = []
    if part is None:
        notes.append("The step log of the studio started on " + (log_day or "a later date") + ": opened, description, upload and proposals are not recorded before it.")
    elif part:
        notes.append("The step log of the studio started on " + log_day + ": the first four funnel steps count only from that day.")

    def rounds_on(d):
        if logged(d):
            return sum(1 for e in ev if e["e"] in ("proposte", "proposte_anonime") and _day(e["t"]) == d)
        return sum(1 for s in conv for r in s["rounds"] if _day(r) == d) or NR

    per_day = [[d, visits({"aperto"}, d) if logged(d) else NR, rounds_on(d),
                sum(1 for a in signups if _day(a["verificato"]) == d), sum(1 for p in paid if _day(p["pagato"]) == d)] for d in days]

    src = {}
    for e in ev:
        if e["e"] == "aperto":
            k = _src(e["src"])
            src.setdefault(k, set()).add(e["v"] or id(e))
    sources = sorted(([k, len(v)] for k, v in src.items()), key=lambda r: -r[1])
    sources.append(["Main site: which button", NR])

    errors = [[d, sum(1 for e in ev if e["e"] == "errore_generazione" and _day(e["t"]) == d) if logged(d) else NR, NR,
               sum(1 for p in checkouts if _day(p["creato"]) == d and p["stato"] != "pagato")] for d in days]

    prod = {}
    for s in conv:
        if s["first"] and lo <= s["first"] < hi and s["prodotto"]:
            k = PRODUCTS.get(s["prodotto"], "Other")
            prod[k] = prod.get(k, 0) + 1
    products = sorted(([k, v] for k, v in prod.items()), key=lambda r: -r[1])

    return {"notes": notes, "tables": [
        _tbl("studio_funnel", "Studio funnel", ["Step", "Count", "% of previous step"], funnel,
             "Opened, description, upload, proposals and design selected count browser visits (no cookies, a random id kept for the visit). "
             "Accounts and payments come from the studio database. " + ("Our own accounts and payments are excluded; our own browser visits cannot be told apart." if exclude_own else "")),
        _tbl("studio_per_day", "Studio per day", ["Date", "Visits", "Proposal rounds", "Sign-ups", "Payments"], per_day),
        _tbl("studio_sources", "Where studio visitors come from", ["Source", "Visits"], sources,
             "From the visit that opened the studio. Links from the main site carry no button name, so the button is not recorded."),
        _tbl("studio_errors", "Studio errors per day", ["Date", "Failed generations", "Failed uploads", "Checkouts not completed"], errors,
             "Failed uploads are not stored. A checkout not completed is a payment started and not paid: cancelled and abandoned are not told apart."),
        _tbl("studio_products", "Product types described", ["Category", "Conversations"], products,
             "Category chosen by the studio from the description. Conversations are kept 30 days, so older periods show fewer."),
    ]}


@bp.get("/api/stats/totali")
def stats_totali():
    want = os.environ.get("STATS_KEY_SHA", "")
    key = request.headers.get("X-Stats-Key", "")
    if not want or not key or not hmac.compare_digest(hashlib.sha256(key.encode()).hexdigest(), want):
        abort(404)
    try:
        d0 = date.fromisoformat(request.args.get("from", ""))
        d1 = date.fromisoformat(request.args.get("to", ""))
    except ValueError:
        return jsonify(error="dates"), 400
    if d1 < d0 or (d1 - d0).days > 400:
        return jsonify(error="dates"), 400
    r = jsonify(totals(d0, d1, request.args.get("exclude_own") == "1"))
    r.headers["Cache-Control"] = "no-store"
    r.headers["X-Robots-Tag"] = "noindex"
    return r
