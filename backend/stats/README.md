# Private statistics page

One page with site and studio totals for marketing. It reads only and shows counts only.

## What is in this folder
- `index.php` — the page (login, period, tables, CSV downloads). The only file the web server serves.
- `lib.php` — the queries. SELECT only; SQLite opened with the read-only flag and `query_only`, MySQL through a SELECT-only user.
- `config.sample.php` — copy to `config.php` on the server. `config.php` is never in the repository.
- `data/` — login log (date and time only) and lockout counters of this page. Never served.
- `.htaccess` — only `index.php` is reachable, HTTPS only, `noindex`, no listing.

## Install (by hand, not by the GitHub deploy: `backend/**` is excluded from it)
1. Upload this folder to the root of ultrapixel.it under a name that is hard to guess (`stats-<random>`). Do not write the name in the code or in commits.
2. Create `config.php` from `config.sample.php`. If the site backend uses SQLite, `site_db` already points to `../backend/data/leads.sqlite`.
   If it uses MySQL, create a user with SELECT only on the database and fill `site_dsn`, `site_user`, `site_pass`.
3. Open the page: while `hash` is empty it shows a form that turns a password into the line to paste in `config.php`. It stores nothing.
4. Studio: set `STATS_KEY_SHA` (sha256 of `studio_key`) on the Render service of the studio. Without it the studio answers 404 and the section shows "not connected".

## Rules for the numbers
Europe/Rome days. A visit = page views with the same origin (site, landing page, utm source/medium/campaign, referring host) less than 30 minutes apart.
Removed as automated: ad-tech, monitoring and scanner referrers; visits with 3 or more pages in the same second. Our own: Render previews, `utm_source=test…`, requests from UltraPixel email addresses.
Google Ads: `utm_source=google` with `utm_medium=g` (or cpc), or a stored `gclid` on a request.
