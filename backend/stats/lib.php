<?php
// UltraPixel private statistics page — data layer. Reads only, and returns totals only.
// Nothing here writes to the site database: SQLite is opened with the read-only flag plus query_only,
// MySQL uses a SELECT-only user plus a read-only transaction. Only SELECT statements exist in this file.
declare(strict_types=1);

// The hosting may run PHP 7.4: small fallbacks for the PHP 8 string helpers used here.
if (!function_exists('str_contains')) { function str_contains(string $h, string $n): bool { return $n === '' || strpos($h, $n) !== false; } }
if (!function_exists('str_starts_with')) { function str_starts_with(string $h, string $n): bool { return strncmp($h, $n, strlen($n)) === 0; } }

const TZ = 'Europe/Rome';
const VISIT_GAP = 1800;          // a visit = page views of the same origin less than 30 minutes apart
const BURST_PAGES = 3;           // 3 or more pages in the same second = automated
const AUTOMATED_REF = ['doubleclick', 'googlesyndication', 'googleadservices', 'adservice.google', 'safeframe', 'tpc.googlesyndication',
  'storage.googleapis.com', 'amazon-adsystem', 'adsystem', 'creative-preview', 'adform', 'roku.com', 'criteo', 'taboola', 'outbrain', 'adnxs', 'semrush', 'ahrefs', 'majestic', 'mj12', 'moz.com', 'similarweb', 'screaming', 'urlscan', 'netcraft',
  'gtmetrix', 'pagespeed', 'lighthouse', 'pingdom', 'uptimerobot', 'statuscake', 'site24x7', 'webpagetest', 'builtwith', 'wappalyzer',
  'virustotal', 'sucuri', 'scanner', 'crawler', 'spider', 'headless', 'localhost', '127.0.0.1'];
const OWN_REF = ['onrender.com'];
const EVENT_COLS = 'created_at, event, path, lang, source, utm_source, utm_medium, utm_campaign, ref_host, landing_page, props';

function cfg(): array {
  static $c; if ($c === null) { $f = getenv('UP_STATS_CONFIG') ?: __DIR__ . '/config.php'; $c = is_file($f) ? require $f : []; }
  return $c;
}

/** Site database, read-only. */
function site_db(): PDO {
  static $p; if ($p) return $p;
  $c = cfg(); $o = [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC];
  if (!empty($c['site_dsn'])) {
    $p = new PDO($c['site_dsn'], $c['site_user'] ?? '', $c['site_pass'] ?? '', $o);
    $p->exec('SET SESSION TRANSACTION READ ONLY');
  } else {
    $f = $c['site_db'] ?? '';
    if (!is_file($f)) throw new RuntimeException('site database not found');
    $p = new PDO('sqlite:' . $f, null, null, $o + [PDO::SQLITE_ATTR_OPEN_FLAGS => PDO::SQLITE_OPEN_READONLY]);
    $p->exec('PRAGMA query_only = ON');
  }
  return $p;
}

function sel(string $sql, array $args = []): array {
  if (!preg_match('/^\s*SELECT\s/i', $sql)) throw new LogicException('read-only page');
  $q = site_db()->prepare($sql); $q->execute($args); return $q->fetchAll();
}

function has_col(string $t, string $c): bool {
  static $m = [];
  if (!isset($m[$t])) { try { $r = site_db()->query("SELECT * FROM $t LIMIT 1"); $m[$t] = []; for ($i = 0; $i < $r->columnCount(); $i++) $m[$t][] = $r->getColumnMeta($i)['name']; } catch (Throwable $e) { $m[$t] = []; } }
  return in_array($c, $m[$t], true);
}

// ---------- dates ----------
function rome(): DateTimeZone { static $z; return $z ??= new DateTimeZone(TZ); }
function utc_str(string $ymd, bool $end = false): string {   // Rome midnight -> UTC 'Y-m-d H:i:s' (end = midnight of the next day)
  $d = new DateTimeImmutable($ymd . ' 00:00:00', rome()); if ($end) $d = $d->modify('+1 day');
  return $d->setTimezone(new DateTimeZone('UTC'))->format('Y-m-d H:i:s');
}
function ts_utc(string $s): int { return (new DateTimeImmutable($s, new DateTimeZone('UTC')))->getTimestamp(); }
function day_of(int $t): string { return (new DateTimeImmutable('@' . $t))->setTimezone(rome())->format('Y-m-d'); }
function days(string $from, string $to): array { $o = []; for ($d = new DateTimeImmutable($from); $d->format('Y-m-d') <= $to; $d = $d->modify('+1 day')) $o[] = $d->format('Y-m-d'); return $o; }

// ---------- sources ----------
function host_of(?string $url): string {
  $u = trim((string)$url); if ($u === '') return '';
  $h = parse_url(str_contains($u, '//') ? $u : "https://$u", PHP_URL_HOST);
  return strtolower(preg_replace('/^www\./', '', (string)$h));
}

/** Source of a visit or request, as in the brief: Ads, organic, each AI by name, LinkedIn organic/paid, social, each referring site, direct. */
function source_of(string $utm, string $medium, string $ref): string {
  $u = strtolower(trim($utm)); $m = strtolower(trim($medium)); $r = strtolower(trim($ref)); $s = "$u $r";
  $paid = (bool)preg_match('/^(g|cpc|ppc|paid|paidsearch|paid_search|sem|ads?|display|paid_social|paidsocial|sponsored)$/', $m);
  if ($paid && preg_match('/^(google|googleads|adwords|google_ads)$/', $u)) return 'Google Ads';
  if (str_contains($s, 'chatgpt') || str_contains($s, 'openai')) return 'ChatGPT';
  foreach (['perplexity' => 'Perplexity', 'copilot' => 'Microsoft Copilot', 'gemini' => 'Gemini', 'claude' => 'Claude', 'anthropic' => 'Claude',
            'mistral' => 'Mistral Le Chat', 'deepseek' => 'DeepSeek', 'you.com' => 'You.com', 'phind' => 'Phind', 'poe.com' => 'Poe', 'meta.ai' => 'Meta AI', 'grok' => 'Grok'] as $k => $n)
    if (str_contains($s, $k)) return $n;
  if (str_contains($s, 'linkedin') || str_contains($s, 'lnkd')) return $paid ? 'LinkedIn paid' : 'LinkedIn organic';
  if ($u === 'google' || preg_match('/(^|\.)google\.[a-z.]+$/', $r)) return 'Google organic';
  foreach (['bing', 'duckduckgo', 'yahoo', 'ecosia', 'qwant', 'yandex', 'baidu', 'search.brave', 'startpage', 'seznam'] as $k) if (str_contains($s, $k)) return 'Other search';
  foreach (['facebook', 'instagram', 'fb.', 't.co', 'twitter', 'x.com', 'youtube', 'pinterest', 'tiktok', 'reddit', 'threads.net', 'whatsapp'] as $k)
    if ($r === $k || str_starts_with($r, $k) || str_contains($s, $k)) return 'Other social';
  if ($u !== '') return 'Campaign: ' . $u;
  if ($r !== '') return 'Site: ' . $r;
  return 'Direct';
}

/** Family for the chart (few colours). */
function family(string $src): string {
  if ($src === 'Google Ads' || $src === 'Google organic' || $src === 'Direct') return $src;
  if (str_starts_with($src, 'LinkedIn')) return 'LinkedIn';
  if (in_array($src, ['ChatGPT', 'Perplexity', 'Microsoft Copilot', 'Gemini', 'Claude', 'Mistral Le Chat', 'DeepSeek', 'You.com', 'Phind', 'Poe', 'Meta AI', 'Grok'], true)) return 'AI assistants';
  if ($src === 'Other search' || $src === 'Other social') return 'Other search and social';
  return 'Other sites and campaigns';
}
const FAMILIES = ['Google Ads', 'Google organic', 'AI assistants', 'LinkedIn', 'Other search and social', 'Other sites and campaigns', 'Direct'];

// The events do not store the host: French pages are only on ultrapixel.fr (since 28/11/2026; before, /fr/ on ultrapixel.it counted here as .fr too).
function domain_of(?string $lang): string { return $lang === 'fr' ? 'ultrapixel.fr' : 'ultrapixel.it'; }
function is_duplicate(string $path, ?string $lang): bool {
  if (preg_match('#/index\.html$#', $path)) return true;
  if ($lang === 'fr') return (bool)preg_match('#^/(it|en|de)(/|$)#', $path);
  return (bool)preg_match('#^/fr(/|$)#', $path);
}
function is_blog(string $p): bool { return (bool)preg_match('#^/(?:[a-z]{2}/)?blog/.+#', $p); }
function is_ads(array $e): bool { return source_of($e['utm_source'] ?? '', $e['utm_medium'] ?? '', '') === 'Google Ads'; }

// ---------- site: events -> visits ----------
/** Events of [from, to] (Rome days) grouped in visits; automated traffic separated with its reason. */
function site_visits(string $from, string $to, bool $exclude_own): array {
  $rows = sel('SELECT ' . EVENT_COLS . ' FROM web_events WHERE created_at >= ? AND created_at < ? ORDER BY created_at, id', [utc_str($from), utc_str($to, true)]);
  $groups = [];
  foreach ($rows as $r) {
    if ($r['event'] === 'page_leave') continue;   // time and scroll: counted apart, in site_engagement()
    $r['t'] = ts_utc($r['created_at']); $r['path'] = (string)$r['path'];
    $k = implode('|', [domain_of($r['lang']), $r['landing_page'], strtolower((string)$r['utm_source']), strtolower((string)$r['utm_medium']), (string)$r['utm_campaign'], strtolower((string)$r['ref_host'])]);
    $g = &$groups[$k];
    if (!$g || $r['t'] - end($g)['last'] > VISIT_GAP) $g[] = ['ev' => [], 'last' => 0];
    $i = array_key_last($g); $g[$i]['ev'][] = $r; $g[$i]['last'] = $r['t'];
    unset($g);
  }
  $visits = []; $removed = []; $own = 0;
  foreach ($groups as $list) foreach ($list as $v) {
    $ev = $v['ev']; $f = $ev[0]; $pv = array_values(array_filter($ev, fn($e) => $e['event'] === 'page_view'));
    $ref = strtolower((string)$f['ref_host']);
    $reason = '';
    foreach (AUTOMATED_REF as $a) if ($ref !== '' && str_contains($ref, $a)) { $reason = 'ad-tech or scanner referrer'; break; }
    if ($reason === '') { $per = []; foreach ($pv as $e) $per[$e['t']] = ($per[$e['t']] ?? 0) + 1; if ($per && max($per) >= BURST_PAGES) $reason = 'many pages within one second'; }
    if ($reason !== '') { $removed[] = ['day' => day_of($f['t']), 'reason' => $reason, 'hits' => count($ev), 'domain' => domain_of($f['lang'])]; continue; }
    $mine = false; foreach (OWN_REF as $a) if (str_contains($ref, $a)) $mine = true;
    if (preg_match('/^(test|preview|internal)/i', (string)$f['utm_source'])) $mine = true;
    if ($mine) { $own++; if ($exclude_own) continue; }
    if (!$pv) continue;   // clicks without a page view in the period (visit started before it)
    $visits[] = ['day' => day_of($pv[0]['t']), 't' => $pv[0]['t'], 'src' => source_of((string)$f['utm_source'], (string)$f['utm_medium'], (string)$f['ref_host']),
      'ads' => is_ads($f), 'campaign' => (string)$f['utm_campaign'], 'landing' => (string)($f['landing_page'] ?: $pv[0]['path']), 'domain' => domain_of($f['lang']),
      'lang' => (string)$f['lang'], 'pages' => array_column($pv, 'path'), 'ev' => $ev, 'own' => $mine];
  }
  return ['visits' => $visits, 'removed' => $removed, 'own' => $own, 'raw' => count($rows)];
}

// ---------- site: requests (counts only: no name, company, email, message is ever selected) ----------
function site_requests(string $from, string $to, bool $exclude_own): array {
  $own = cfg()['own_domains'] ?? []; $emails = cfg()['own_emails'] ?? [];
  $cond = []; $args = [];
  foreach ($own as $d) { $cond[] = 'LOWER(email) LIKE ?'; $args[] = '%@' . strtolower($d); }
  foreach ($emails as $e) { $cond[] = 'LOWER(email) = ?'; $args[] = strtolower($e); }
  $flag = $cond ? '(CASE WHEN ' . implode(' OR ', $cond) . ' THEN 1 ELSE 0 END)' : '0';
  $gclid = has_col('web_leads', 'gclid') ? "(CASE WHEN gclid IS NOT NULL AND gclid <> '' THEN 1 ELSE 0 END)" : '0';
  $rows = sel("SELECT created_at, request_type, lang, landing_page, utm_source, utm_medium, utm_campaign, referrer, status, $flag AS own, $gclid AS has_gclid
               FROM web_leads WHERE created_at >= ? AND created_at < ? ORDER BY created_at", array_merge($args, [utc_str($from), utc_str($to, true)]));
  $out = [];
  foreach ($rows as $r) {
    if (($r['status'] ?? '') === 'spam') continue;
    if ($exclude_own && (int)$r['own']) continue;
    $ads = (int)$r['has_gclid'] || is_ads($r);
    $out[] = ['day' => day_of(ts_utc($r['created_at'])), 'type' => (string)($r['request_type'] ?: 'other'), 'landing' => (string)$r['landing_page'],
      'src' => $ads ? 'Google Ads' : source_of((string)$r['utm_source'], (string)$r['utm_medium'], host_of($r['referrer'])), 'ads' => $ads,
      'campaign' => (string)$r['utm_campaign'], 'domain' => domain_of($r['lang'])];
  }
  return $out;
}

// ---------- site: time and scroll (event page_leave, one per page load; the last value of each page load counts) ----------
function site_engagement(string $from, string $to, bool $ex, string $site, array $vis): array {
  $first = sel("SELECT MIN(created_at) AS t FROM web_events WHERE event = 'page_leave'")[0]['t'] ?? null;
  $start = $first ? day_of(ts_utc($first)) : null;
  if (!$start || $start > $to) return ['start' => $start, 'summary' => [], 'tables' => []];
  $rows = sel("SELECT created_at, path, lang, utm_source, utm_medium, ref_host, props FROM web_events WHERE event = 'page_leave' AND created_at >= ? AND created_at < ?", [utc_str($from), utc_str($to, true)]);
  $pl = [];
  foreach ($rows as $r) {
    $ref = strtolower((string)$r['ref_host']); $skip = false;
    foreach (AUTOMATED_REF as $a) if ($ref !== '' && str_contains($ref, $a)) $skip = true;
    if ($ex) { foreach (OWN_REF as $a) if (str_contains($ref, $a)) $skip = true; if (preg_match('/^(test|preview|internal)/i', (string)$r['utm_source'])) $skip = true; }
    if ($skip || ($site !== '' && domain_of($r['lang']) !== $site)) continue;
    $p = json_decode((string)$r['props'], true) ?: []; $id = (string)($p['pv'] ?? ''); if ($id === '') continue;
    $k = $r['path'] . '|' . $id;
    if (!isset($pl[$k]) || (int)($p['n'] ?? 0) >= $pl[$k]['n'])
      $pl[$k] = ['n' => (int)($p['n'] ?? 0), 'path' => (string)$r['path'], 'src' => source_of((string)$r['utm_source'], (string)$r['utm_medium'], $ref),
                 'sec' => max(0, min(1800, (int)($p['sec'] ?? 0))), 'scr' => max(0.0, min(200.0, (float)($p['screens'] ?? 0))), 'h' => max(1.0, min(200.0, (float)($p['height'] ?? 1))), 'bot' => (int)!empty($p['bottom'])];
  }
  $agg = function (array $list) { $n = count($list); if (!$n) return [0, '–', '–', '–', '–'];
    $sec = array_column($list, 'sec'); sort($sec); $med = $sec[intdiv($n - 1, 2)];
    return [$n, fmt_sec(array_sum($sec) / $n), fmt_sec($med), number_format(array_sum(array_column($list, 'scr')) / $n, 1) . ' of ' . number_format(array_sum(array_column($list, 'h')) / $n, 1),
            pct(array_sum(array_column($list, 'bot')), $n)]; };
  $visits = count(array_filter($vis, fn($v) => $v['day'] >= $start));   // visits of the days with time data only
  $all = array_values($pl); $A = $agg($all); $tot = array_sum(array_column($all, 'sec'));
  $summary = [['Time per visit (average)', $visits ? fmt_sec($tot / $visits) : '–'], ['Time per page (average)', $A[1]], ['Screens seen per page', $A[3]], ['Pages read to the bottom', $A[4]]];
  $by = function (string $f) use ($all, $agg) { $g = []; foreach ($all as $x) $g[$x[$f]][] = $x; uasort($g, fn($a, $b) => count($b) <=> count($a)); $o = [];
    foreach ($g as $k => $l) $o[] = array_merge([$k], $agg($l)); return $o; };
  $head = ['Page views measured', 'Average time', 'Median time', 'Screens seen (of page length)', 'Read to the bottom'];
  $note = 'Time = seconds the page was visible on screen (another tab or a locked phone does not count). Screens = how far down the page was read; one screen is the height of the visitor\'s window.'
        . ($start > $from ? " Recorded from $start: earlier days have no time or scroll data." : '');
  return ['start' => $start, 'summary' => $summary, 'tables' => [
    tbl('time_scroll_pages', 'Time and scroll per page', array_merge(['Page'], $head), array_slice($by('path'), 0, 60), $note),
    tbl('time_scroll_sources', 'Time and scroll per source', array_merge(['Source'], $head), $by('src'), $note)]];
}
function fmt_sec($s): string { $s = (int)round((float)$s); return $s >= 60 ? intdiv($s, 60) . ' min ' . str_pad((string)($s % 60), 2, '0', STR_PAD_LEFT) . ' s' : $s . ' s'; }

// ---------- tables ----------
function pct($a, $b): string { return $b ? number_format(100 * $a / $b, 0) . '%' : '–'; }
function ratio($a, $b, int $dec = 1): string { return $b ? number_format($a / $b, $dec) : '–'; }
function main_of(array $counts): string { if (!$counts) return '–'; arsort($counts); return (string)array_key_first($counts); }
function tbl(string $id, string $title, array $head, array $rows, string $note = ''): array { return compact('id', 'title', 'head', 'rows', 'note'); }

const ACTIONS = ['quote' => 'Quote button', 'sample' => 'Sample button', 'contact' => 'Contact button', 'partner' => 'Partner button', 'email' => 'Email link', 'phone' => 'Phone link'];

function site_report(string $from, string $to, bool $ex, string $site = ''): array {
  // $site: '' = both sites, 'ultrapixel.it' or 'ultrapixel.fr' = one site only
  $only = fn(array $rows) => $site === '' ? $rows : array_values(array_filter($rows, fn($r) => $r['domain'] === $site));
  $V = site_visits($from, $to, $ex); $V['removed'] = $site === '' ? $V['removed'] : array_values(array_filter($V['removed'], fn($r) => ($r['domain'] ?? '') === $site));
  $vis = $only($V['visits']); $req = $only(site_requests($from, $to, $ex)); $D = days($from, $to);
  $n = count($vis); $pv = array_sum(array_map(fn($v) => count($v['pages']), $vis));
  // previous period of the same length
  $len = count($D); $pf = (new DateTimeImmutable($from))->modify("-$len day")->format('Y-m-d'); $pt = (new DateTimeImmutable($from))->modify('-1 day')->format('Y-m-d');
  $P = $only(site_visits($pf, $pt, $ex)['visits']); $pr = $only(site_requests($pf, $pt, $ex));
  $ppv = array_sum(array_map(fn($v) => count($v['pages']), $P));
  $summary = [['Visits', $n, count($P)], ['Page views', $pv, $ppv], ['Pages per visit', ratio($pv, $n), ratio($ppv, count($P))], ['Requests', count($req), count($pr)]];

  // 2. visits per day by source family
  $daily = array_fill_keys($D, array_fill_keys(FAMILIES, 0));
  foreach ($vis as $v) if (isset($daily[$v['day']])) $daily[$v['day']][family($v['src'])]++;
  $t2 = tbl('visits_per_day', 'Visits per day by source', array_merge(['Date'], FAMILIES, ['Total']),
    array_map(fn($d) => array_merge([$d], array_values($daily[$d]), [array_sum($daily[$d])]), $D));

  // 3. sources
  $S = [];
  foreach ($vis as $v) { $s = &$S[$v['src']]; $s['v'] = ($s['v'] ?? 0) + 1; $s['p'] = ($s['p'] ?? 0) + count($v['pages']); $s['one'] = ($s['one'] ?? 0) + (count($v['pages']) === 1 ? 1 : 0); unset($s); }
  foreach ($req as $r) { $S[$r['src']]['r'] = ($S[$r['src']]['r'] ?? 0) + 1; }
  uasort($S, fn($a, $b) => ($b['v'] ?? 0) <=> ($a['v'] ?? 0));
  $t3 = tbl('sources', 'Sources', ['Source', 'Visits', 'Share', 'Pages per visit', 'One-page visits', 'Requests', 'Requests per 100 visits'],
    array_map(fn($k, $s) => [$k, $s['v'] ?? 0, pct($s['v'] ?? 0, $n), ratio($s['p'] ?? 0, $s['v'] ?? 0), pct($s['one'] ?? 0, $s['v'] ?? 0), $s['r'] ?? 0, ($s['v'] ?? 0) ? number_format(100 * ($s['r'] ?? 0) / $s['v'], 1) : '–'], array_keys($S), $S),
    'Requests are counted by the source stored with each request. A request whose source had no visit in the period shows 0 visits.');

  // 4. pages (visits that opened the page; exit = last page of the visit)
  $pg = [];
  foreach ($vis as $v) {
    foreach (array_unique($v['pages']) as $p) { $pg[$p]['v'] = ($pg[$p]['v'] ?? 0) + 1; $pg[$p]['src'][$v['src']] = ($pg[$p]['src'][$v['src']] ?? 0) + 1; }
    foreach ($v['pages'] as $p) $pg[$p]['pv'] = ($pg[$p]['pv'] ?? 0) + 1;
    $last = end($v['pages']); $pg[$last]['exit'] = ($pg[$last]['exit'] ?? 0) + 1;
  }
  uasort($pg, fn($a, $b) => $b['v'] <=> $a['v']);
  $prow = fn($p, $x) => [$p, $x['v'], $x['pv'] ?? 0, main_of($x['src'] ?? []), pct($x['exit'] ?? 0, $x['v'])];
  $ph = ['Page', 'Visits', 'Page views', 'Main source', 'Left from this page'];
  $site_pages = array_filter($pg, fn($p) => !is_blog($p), ARRAY_FILTER_USE_KEY); $blog = array_filter($pg, fn($p) => is_blog($p), ARRAY_FILTER_USE_KEY);
  $t4 = tbl('pages', 'Pages (top 30, blog articles excluded)', $ph, array_map($prow, array_slice(array_keys($site_pages), 0, 30), array_slice($site_pages, 0, 30)));
  $t4b = tbl('blog', 'Blog articles', $ph, array_map($prow, array_keys($blog), $blog));

  // 5. landing pages
  $L = [];
  foreach ($vis as $v) { $L[$v['landing']]['v'] = ($L[$v['landing']]['v'] ?? 0) + 1; $L[$v['landing']]['src'][$v['src']] = ($L[$v['landing']]['src'][$v['src']] ?? 0) + 1; }
  foreach ($req as $r) if ($r['landing'] !== '') $L[$r['landing']]['r'] = ($L[$r['landing']]['r'] ?? 0) + 1;
  uasort($L, fn($a, $b) => ($b['v'] ?? 0) <=> ($a['v'] ?? 0));
  $t5 = tbl('landing_pages', 'Landing pages', ['Landing page', 'Visits', 'Main source', 'Requests'], array_map(fn($p, $x) => [$p, $x['v'] ?? 0, main_of($x['src'] ?? []), $x['r'] ?? 0], array_keys($L), $L));

  // 6. actions per day and per source
  $AK = array_merge(array_values(ACTIONS), ['Form started', 'Form sent', 'Form error']);
  $ad = array_fill_keys($D, array_fill_keys($AK, 0)); $as = [];
  foreach ($vis as $v) foreach ($v['ev'] as $e) {
    $k = $e['event'] === 'cta_click' ? (ACTIONS[json_decode((string)$e['props'], true)['kind'] ?? ''] ?? null)
       : (['form_start' => 'Form started', 'form_success' => 'Form sent', 'form_error' => 'Form error'][$e['event']] ?? null);
    if (!$k) continue; $d = day_of($e['t']);
    if (isset($ad[$d])) $ad[$d][$k]++;
    $as[$v['src']] ??= array_fill_keys($AK, 0); $as[$v['src']][$k]++;
  }
  $t6 = tbl('actions_per_day', 'Actions per day', array_merge(['Date'], $AK), array_map(fn($d) => array_merge([$d], array_values($ad[$d])), $D),
    'Not recorded by the site statistics: clicks on the link to the studio and on WhatsApp (they reach Google Tag Manager only, for visitors who accept cookies).');
  uasort($as, fn($a, $b) => array_sum($b) <=> array_sum($a));
  $t6b = tbl('actions_per_source', 'Actions per source', array_merge(['Source'], $AK), array_map(fn($s, $x) => array_merge([$s], array_values($x)), array_keys($as), $as));

  // 7. requests
  $types = array_values(array_unique(array_merge(['quote', 'samples', 'specialist'], array_column($req, 'type'))));
  $rd = array_fill_keys($D, array_fill_keys($types, 0)); foreach ($req as $r) if (isset($rd[$r['day']])) $rd[$r['day']][$r['type']]++;
  $t7 = tbl('requests_per_day', 'Requests per day by type', array_merge(['Date'], $types, ['Total']), array_map(fn($d) => array_merge([$d], array_values($rd[$d]), [array_sum($rd[$d])]), $D),
    'Saved requests from the site forms, without requests marked as spam. Counts only.');
  $by = function (string $f) use ($req) { $o = []; foreach ($req as $r) { $k = $r[$f] !== '' ? $r[$f] : '(not stored)'; $o[$k] = ($o[$k] ?? 0) + 1; } arsort($o); return array_map(fn($k, $c) => [$k, $c], array_keys($o), $o); };
  $t7b = tbl('requests_by_source', 'Requests by source', ['Source', 'Requests'], $by('src'));
  $t7c = tbl('requests_by_landing', 'Requests by landing page', ['Landing page', 'Requests'], $by('landing'));

  // 8. Google Ads
  $G = [];
  foreach ($vis as $v) if ($v['ads']) {
    $k = $v['day'] . '|' . $v['landing'] . '|' . $v['campaign']; $g = &$G[$k]; $g['v'] = ($g['v'] ?? 0) + 1;
    foreach ($v['ev'] as $e) { if ($e['event'] === 'cta_click') $g['c'] = ($g['c'] ?? 0) + 1; if ($e['event'] === 'form_success') $g['f'] = ($g['f'] ?? 0) + 1; }
    unset($g);
  }
  foreach ($req as $r) if ($r['ads']) { $k = $r['day'] . '|' . $r['landing'] . '|' . $r['campaign']; $G[$k]['r'] = ($G[$k]['r'] ?? 0) + 1; }
  ksort($G);
  $t8 = tbl('google_ads', 'Google Ads visits', ['Date', 'Landing page', 'Campaign', 'Visits', 'Buttons clicked', 'Forms sent', 'Requests saved'],
    array_map(function ($k, $g) { [$d, $l, $c] = explode('|', $k, 3); return [$d, $l, $c !== '' ? $c : '(not stored)', $g['v'] ?? 0, $g['c'] ?? 0, $g['f'] ?? 0, $g['r'] ?? 0]; }, array_keys($G), $G),
    'A Google Ads visit lands with utm_source=google and utm_medium=g (or cpc). The site statistics do not store gclid, gbraid or wbraid; requests do store gclid when the visitor accepted marketing cookies.');

  // 9. languages and domains
  $LD = []; $dup = 0;
  foreach ($vis as $v) { $k = $v['domain'] . '|' . ($v['lang'] ?: '?'); $LD[$k]['v'] = ($LD[$k]['v'] ?? 0) + 1; $LD[$k]['p'] = ($LD[$k]['p'] ?? 0) + count($v['pages']);
    $d = false; foreach ($v['pages'] as $p) if (is_duplicate($p, $v['lang'])) $d = true; if ($d) { $dup++; $LD[$k]['d'] = ($LD[$k]['d'] ?? 0) + 1; } }
  ksort($LD);
  $t9 = tbl('languages_domains', 'Languages and domains', ['Site', 'Page language', 'Visits', 'Page views', 'Visits that reached a duplicate address'],
    array_map(function ($k, $x) { [$s, $l] = explode('|', $k); return [$s, $l, $x['v'], $x['p'], $x['d'] ?? 0]; }, array_keys($LD), $LD),
    'Duplicate address: French pages under ultrapixel.it, Italian/English/German pages under ultrapixel.fr, or an address ending in index.html.');

  // 10. automated traffic removed
  $R = [];
  foreach ($V['removed'] as $x) { $k = $x['day'] . '|' . $x['reason']; $R[$k]['v'] = ($R[$k]['v'] ?? 0) + 1; $R[$k]['h'] = ($R[$k]['h'] ?? 0) + $x['hits']; }
  ksort($R);
  $t10 = tbl('automated', 'Automated traffic removed', ['Date', 'Reason', 'Visits removed', 'Hits removed'],
    array_map(function ($k, $x) { [$d, $r] = explode('|', $k, 2); return [$d, $r, $x['v'], $x['h']]; }, array_keys($R), $R),
    'Hits from user agents containing "bot" are refused by the site when they arrive and are not stored, so they cannot be counted here.');

  $E = site_engagement($from, $to, $ex, $site, $vis);
  return ['summary' => $summary, 'engagement' => $E, 'own' => $V['own'], 'daily' => $daily, 'tables' => array_merge([$t2, $t3], $E['tables'], [$t4, $t4b, $t5, $t6, $t6b, $t7, $t7b, $t7c, $t8, $t9, $t10])];
}

// ---------- studio (totals served by the studio to this page only) ----------
function studio_report(string $from, string $to, bool $ex): array {
  $c = cfg(); if (empty($c['studio_url']) || empty($c['studio_key'])) return ['error' => 'not connected'];
  $u = $c['studio_url'] . '?' . http_build_query(['from' => $from, 'to' => $to, 'exclude_own' => $ex ? 1 : 0]);
  $ctx = stream_context_create(['http' => ['method' => 'GET', 'timeout' => 20, 'ignore_errors' => true, 'header' => 'X-Stats-Key: ' . $c['studio_key'] . "\r\nAccept: application/json\r\n"]]);
  $raw = @file_get_contents($u, false, $ctx);
  $j = $raw ? json_decode($raw, true) : null;
  return is_array($j) && empty($j['error']) ? $j : ['error' => 'the studio did not answer'];
}
