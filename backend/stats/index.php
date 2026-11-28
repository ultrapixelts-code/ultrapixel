<?php
// UltraPixel private statistics page. Shows totals only and changes nothing:
// the only things it writes are its own login log and lockout counters, in data/ next to this file.
declare(strict_types=1);
require __DIR__ . '/lib.php';

const SESSION_HOURS = 12;
const MAX_FAILS = 5;
const LOCK_MINUTES = 10;

$nonce = base64_encode(random_bytes(12));
header('X-Robots-Tag: noindex, nofollow, noarchive');
header('Cache-Control: no-store');
header('Referrer-Policy: no-referrer');
header('X-Frame-Options: DENY');
header('X-Content-Type-Options: nosniff');
header("Content-Security-Policy: default-src 'none'; style-src 'nonce-$nonce'; script-src 'nonce-$nonce'; img-src 'self' data:; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");

$https = ($_SERVER['HTTPS'] ?? '') === 'on' || ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') === 'https' || getenv('UP_STATS_TEST');
if (!$https) { http_response_code(403); exit('HTTPS only'); }

function h($v): string { return htmlspecialchars((string)($v ?? ''), ENT_QUOTES, 'UTF-8'); }
function self_path(): string { return strtok($_SERVER['REQUEST_URI'] ?? '/', '?') ?: '/'; }

// ---------- login ----------
function data_file(string $n): string { return __DIR__ . '/data/' . $n; }
function caller(): string { return substr(hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . '|' . gmdate('Y-m-d') . '|' . __DIR__), 0, 16); }   // not stored as an address
function locks(?array $set = null): array {
  $f = data_file('lockout.json');
  if ($set !== null) { @file_put_contents($f, json_encode($set), LOCK_EX); return $set; }
  $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : []; return is_array($j) ? $j : [];
}
function locked(): bool {
  $l = locks(); $now = time(); $l = array_filter($l, fn($x) => $x['t'] > $now - LOCK_MINUTES * 60);
  $mine = array_filter($l, fn($x) => $x['k'] === caller());
  return count($mine) >= MAX_FAILS || count($l) >= 4 * MAX_FAILS;   // per caller, plus a cap for everybody together
}
function failed(): void { $l = locks(); $now = time(); $l = array_values(array_filter($l, fn($x) => $x['t'] > $now - LOCK_MINUTES * 60)); $l[] = ['k' => caller(), 't' => $now]; locks($l); }
function log_login(string $what): void { @file_put_contents(data_file('logins.log'), (new DateTimeImmutable('now', rome()))->format('Y-m-d H:i') . " $what\n", FILE_APPEND | LOCK_EX); }

session_name('up_stats');
session_set_cookie_params(['lifetime' => 0, 'path' => self_path(), 'secure' => true, 'httponly' => true, 'samesite' => 'Strict']);
session_start();
$csrf = $_SESSION['csrf'] ??= bin2hex(random_bytes(16));
$c = cfg();
$ok = !empty($_SESSION['in']) && time() - (int)$_SESSION['in'] < SESSION_HOURS * 3600;
if (!$ok) unset($_SESSION['in']);

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'POST') {
  if (!hash_equals($csrf, (string)($_POST['csrf'] ?? ''))) { http_response_code(400); exit('Expired form, reload the page.'); }
  if (($_POST['a'] ?? '') === 'out') { $_SESSION = []; session_destroy(); header('Location: ' . self_path(), true, 303); exit; }
  if (($_POST['a'] ?? '') === 'hash' && empty($c['hash'])) {   // first set-up only: shows the hash to paste into config.php, stores nothing
    $pw = (string)($_POST['p'] ?? '');
    setup_page($csrf, $nonce, strlen($pw) >= 14 ? password_hash($pw, PASSWORD_DEFAULT) : '', strlen($pw) >= 14 ? '' : 'Use at least 14 characters.'); exit;
  }
  if (($_POST['a'] ?? '') === 'in') {
    $msg = '';
    if (empty($c['hash'])) $msg = 'The page is not open yet.';
    elseif (locked()) { $msg = 'Too many attempts. Try again in a few minutes.'; log_login('locked'); }
    elseif (hash_equals((string)$c['user'], (string)($_POST['u'] ?? '')) && password_verify((string)($_POST['p'] ?? ''), (string)$c['hash'])) {
      session_regenerate_id(true); $_SESSION['in'] = time(); $_SESSION['csrf'] = bin2hex(random_bytes(16)); log_login('login'); header('Location: ' . self_path(), true, 303); exit;
    } else { failed(); log_login('wrong password'); usleep(600000); $msg = 'Wrong user name or password.'; }
    login_page($msg, $csrf, $nonce); exit;
  }
  http_response_code(405); exit;
}
if (!$ok && empty($c['hash'])) { setup_page($csrf, $nonce); exit; }
if (!$ok) { login_page('', $csrf, $nonce); exit; }

// ---------- period ----------
$today = (new DateTimeImmutable('now', rome()))->format('Y-m-d');
$d = fn(string $m) => (new DateTimeImmutable($today))->modify($m)->format('Y-m-d');
$presets = ['Yesterday' => [$d('-1 day'), $d('-1 day')], 'Last 7 days' => [$d('-7 day'), $d('-1 day')], 'Last 30 days' => [$d('-30 day'), $d('-1 day')], 'This month' => [substr($today, 0, 8) . '01', $today]];
$valid = fn($s) => is_string($s) && preg_match('/^\d{4}-\d{2}-\d{2}$/', $s) && checkdate((int)substr($s, 5, 2), (int)substr($s, 8, 2), (int)substr($s, 0, 4));
$from = $valid($_GET['from'] ?? null) ? $_GET['from'] : $presets['Last 7 days'][0];
$to = $valid($_GET['to'] ?? null) ? $_GET['to'] : $presets['Last 7 days'][1];
if ($to < $from) [$from, $to] = [$to, $from];
if (count(days($from, $to)) > 400) $from = (new DateTimeImmutable($to))->modify('-399 day')->format('Y-m-d');
$ex = ($_GET['own'] ?? '1') === '1';
$sites = ['' => 'Both sites', 'ultrapixel.it' => 'ultrapixel.it', 'ultrapixel.fr' => 'ultrapixel.fr'];
$site = array_key_exists((string)($_GET['site'] ?? ''), $sites) ? (string)($_GET['site'] ?? '') : '';

$err = ''; $S = null;
try { $S = site_report($from, $to, $ex, $site); } catch (Throwable $e) { $err = 'Site statistics unavailable: ' . ($e instanceof RuntimeException ? $e->getMessage() : 'database error'); }
$ST = studio_report($from, $to, $ex);

// ---------- CSV download ----------
if (isset($_GET['csv'])) {
  $all = array_merge($S['tables'] ?? [], $ST['tables'] ?? []);
  foreach ($all as $t) if ($t['id'] === $_GET['csv']) {
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="ultrapixel-' . preg_replace('/[^a-z0-9_]/', '', $t['id']) . "-$from-$to.csv\"");
    $o = fopen('php://output', 'w'); fwrite($o, "\xEF\xBB\xBF"); fputcsv($o, $t['head']);
    foreach ($t['rows'] as $r) fputcsv($o, array_map(fn($v) => is_string($v) && preg_match('/^[=+\-@]/', $v) ? "'" . $v : $v, $r));
    exit;
  }
  http_response_code(404); exit('No such table');
}

// ---------- page ----------
$q = fn(array $x) => '?' . http_build_query(array_merge(['from' => $from, 'to' => $to, 'own' => $ex ? 1 : 0, 'site' => $site], $x));
$fmt = fn($v) => is_int($v) ? number_format($v, 0, '.', ',') : (string)$v;
function table_html(array $t, callable $q, callable $fmt): string {
  $o = '<section class="t"><div class="th"><h3>' . h($t['title']) . '</h3><a class="dl" href="' . h($q(['csv' => $t['id']])) . '">Download CSV</a></div>';
  if ($t['note'] !== '') $o .= '<p class="note">' . h($t['note']) . '</p>';
  if (!$t['rows']) return $o . '<p class="empty">No data in this period.</p></section>';
  $isn = fn($v) => is_int($v) || is_float($v) || preg_match('/^[+\-]?[\d.,]+%?$|^–$/u', (string)$v);
  $num = [];   // right-align a column when every recorded value in it is a number
  foreach ($t['head'] as $i => $_) { $vals = array_filter(array_column($t['rows'], $i), fn($v) => $v !== 'not recorded' && $v !== ''); $num[$i] = $i > 0 && $vals && count(array_filter($vals, $isn)) === count($vals); }
  $o .= '<div class="w"><table class="sort"><thead><tr>';
  foreach ($t['head'] as $i => $x) $o .= '<th' . ($num[$i] ? ' class="n"' : '') . '>' . h($x) . '</th>';
  $o .= '</tr></thead><tbody>';
  foreach ($t['rows'] as $r) { $o .= '<tr>'; foreach ($r as $i => $v) $o .= '<td' . (!empty($num[$i]) ? ' class="n"' : '') . '>' . h($fmt($v)) . '</td>'; $o .= '</tr>'; }
  return $o . '</tbody></table></div></section>';
}
function chart_svg(array $daily): string {
  $cols = ['Google Ads' => '#2f5bd3', 'Google organic' => '#7fa0f0', 'AI assistants' => '#0f9d74', 'LinkedIn' => '#0a66c2', 'Other search and social' => '#b98a00', 'Other sites and campaigns' => '#a05bc0', 'Direct' => '#9aa1a9'];
  $days = array_keys($daily); $n = count($days); if (!$n) return '';
  $max = max(1, max(array_map('array_sum', $daily))); $W = 760; $H = 230; $L = 34; $B = 28; $bw = ($W - $L - 6) / $n;
  $step = $max <= 5 ? 1 : (int)ceil($max / 4 / 5) * 5; $top = (int)(ceil($max / $step) * $step); $sy = ($H - $B - 8) / $top;
  $o = "<svg viewBox=\"0 0 $W $H\" role=\"img\" aria-label=\"Visits per day by source\" class=\"chart\">";
  for ($y = 0; $y <= $top; $y += $step) { $py = $H - $B - $y * $sy; $o .= "<line x1=\"$L\" x2=\"$W\" y1=\"$py\" y2=\"$py\" class=\"grid\"/><text x=\"" . ($L - 6) . "\" y=\"" . ($py + 4) . "\" class=\"ax\" text-anchor=\"end\">$y</text>"; }
  $every = max(1, (int)ceil($n / 12));
  foreach ($days as $i => $d) {
    $x = $L + $i * $bw + $bw * 0.15; $w = max(2, $bw * 0.7); $y = $H - $B; $tip = h($d) . ': ' . array_sum($daily[$d]) . ' visits';
    foreach ($cols as $f => $col) { $v = $daily[$d][$f] ?? 0; if (!$v) continue; $hh = $v * $sy; $y -= $hh; $tip .= ' · ' . h($f) . ' ' . $v;
      $o .= sprintf('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"><title>%s %s: %d</title></rect>', $x, $y, $w, $hh, $col, h($d), h($f), $v); }
    if ($i % $every === 0) $o .= sprintf('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>', $x + $w / 2, $H - 10, h(substr($d, 8, 2) . '/' . substr($d, 5, 2)));
  }
  $o .= '</svg><div class="legend">';
  foreach ($cols as $f => $col) $o .= '<span><svg width="11" height="11" aria-hidden="true"><rect width="11" height="11" rx="2" fill="' . $col . '"/></svg> ' . h($f) . '</span>';
  return $o . '</div>';
}

$css = <<<CSS
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#15171a;background:#fff}
header{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid #e4e6e8;padding:12px 20px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}
header h1{font-size:17px;margin:0 12px 0 0}form.p{display:flex;flex-wrap:wrap;gap:8px;align-items:center}form.p select,form.p input[type=date]{font:inherit;padding:5px 6px;border:1px solid #c9cdd1;border-radius:6px}
button,.btn{font:inherit;border:1px solid #2f5bd3;background:#2f5bd3;color:#fff;border-radius:6px;padding:5px 12px;cursor:pointer;text-decoration:none}
.pre a{color:#2f5bd3;text-decoration:none;margin-right:10px;white-space:nowrap}.pre a.on{font-weight:600;text-decoration:underline}
label.own{display:flex;gap:6px;align-items:center;white-space:nowrap}form.out{margin-left:auto}form.out button{background:#fff;color:#2f5bd3}
main{max-width:1180px;margin:0 auto;padding:18px 20px 60px}h2{font-size:21px;margin:34px 0 6px;border-bottom:2px solid #2f5bd3;padding-bottom:4px}h3{font-size:16px;margin:0}
.k{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0}.k div{border:1px solid #e4e6e8;border-radius:10px;padding:12px 14px}
.k b{display:block;font-size:34px;line-height:1.1;font-weight:650}.k span{color:#5b636b;font-size:13px}.k em{font-style:normal;font-size:13px;display:block;margin-top:4px}
.up{color:#0f7a55}.down{color:#b3261e}.t{margin:26px 0}.th{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.dl{font-size:13px;color:#2f5bd3;white-space:nowrap}.note{color:#5b636b;font-size:13px;margin:4px 0 6px}.empty{color:#5b636b}
.w{overflow-x:auto;margin-top:6px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:6px 9px;border-bottom:1px solid #eceef0;text-align:left;vertical-align:top}
th{background:#f6f7f8;font-weight:600;cursor:pointer;user-select:none;white-space:nowrap}th.asc:after{content:" ▲";font-size:10px}th.desc:after{content:" ▼";font-size:10px}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}td{word-break:break-word}.chart{width:100%;height:auto;margin-top:8px}.grid{stroke:#eceef0}.ax{font-size:11px;fill:#5b636b}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:#3d444b;margin:4px 0 0}.legend i{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:5px;vertical-align:-1px}
.warn{background:#fff6e0;border:1px solid #f0d48a;border-radius:8px;padding:10px 14px}.how{margin-top:44px;color:#3d444b;font-size:14px;border-top:1px solid #e4e6e8;padding-top:10px}
.nr{color:#8a6100;font-style:italic}details{margin-top:18px;font-size:13px;color:#5b636b}pre{white-space:pre-wrap}
@media(max-width:640px){header{position:static}.k b{font-size:28px}main{padding:12px}th,td{padding:5px 6px}}
CSS;
?><!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive">
<title>UltraPixel — statistics</title><style nonce="<?= $nonce ?>"><?= $css ?></style></head><body>
<header><h1>UltraPixel statistics</h1>
<form class="p" method="get"><input type="date" name="from" value="<?= h($from) ?>" aria-label="From"> – <input type="date" name="to" value="<?= h($to) ?>" aria-label="To">
<label class="own"><input type="checkbox" name="own" value="1" <?= $ex ? 'checked' : '' ?>> Exclude our own visits and tests</label><input type="hidden" name="own" value="0" disabled id="own0">
<select name="site" aria-label="Site"><?php foreach ($sites as $k => $l) echo '<option value="' . h($k) . '"' . ($k === $site ? ' selected' : '') . '>' . h($l) . '</option>'; ?></select><button>Show</button></form>
<span class="pre"><?php foreach ($presets as $k => [$a, $b]) echo '<a class="' . ($a === $from && $b === $to ? 'on' : '') . '" href="' . h('?' . http_build_query(['from' => $a, 'to' => $b, 'own' => $ex ? 1 : 0, 'site' => $site])) . '">' . h($k) . '</a>'; ?></span>
<form class="out" method="post"><input type="hidden" name="csrf" value="<?= h($_SESSION['csrf']) ?>"><input type="hidden" name="a" value="out"><button>Log out</button></form></header>
<main>
<p class="note">Period <?= h($from) ?> to <?= h($to) ?> (Europe/Rome). Compared with the previous <?= count(days($from, $to)) ?> days.</p>
<h2>Site — <?= $site === '' ? 'ultrapixel.it and ultrapixel.fr' : h($site) ?></h2>
<?php if ($err): ?><p class="warn"><?= h($err) ?></p><?php else: ?>
<div class="k"><?php foreach ($S['summary'] as [$k, $v, $p]) {
  $num = fn($x) => is_numeric(str_replace(',', '', (string)$x)) ? (float)str_replace(',', '', (string)$x) : null; $a = $num($v); $b = $num($p);
  $ch = ($a !== null && $b) ? (($a - $b) / $b * 100) : null;
  echo '<div><span>' . h($k) . '</span><b>' . h($fmt($v)) . '</b><em class="' . ($ch === null ? '' : ($ch >= 0 ? 'up' : 'down')) . '">'
     . ($ch === null ? 'previous period: ' . h($fmt($p)) : sprintf('%+.0f%% vs %s', $ch, h($fmt($p)))) . '</em></div>'; } ?></div>
<?php $E = $S['engagement']; if ($E['summary']): ?><div class="k"><?php foreach ($E['summary'] as [$k, $v]) echo '<div><span>' . h($k) . '</span><b>' . h($v) . '</b>' . ($E['start'] > $from ? '<em>recorded from ' . h($E['start']) . '</em>' : '') . '</div>'; ?></div>
<?php else: ?><p class="note">Time on site and scroll depth: <?= $E['start'] ? 'recorded from ' . h($E['start']) . ', not in this period.' : 'not recorded yet.' ?></p><?php endif; ?>
<?php if (!$ex && $S['own']): ?><p class="note">Includes <?= (int)$S['own'] ?> visits marked as ours (Render previews, test campaigns).</p><?php endif; ?>
<section class="t"><div class="th"><h3>Visits per day</h3><a class="dl" href="<?= h($q(['csv' => 'visits_per_day'])) ?>">Download CSV</a></div><?= chart_svg($S['daily']) ?></section>
<?php foreach ($S['tables'] as $t) echo table_html($t, $q, $fmt); ?>
<?php endif; ?>

<h2>Studio — studio.ultrapixel.it</h2>
<?php if (!empty($ST['error'])): ?><p class="warn">Studio statistics: <?= h($ST['error']) ?>.</p>
<?php else: ?>
<?php if (!empty($ST['notes'])) foreach ($ST['notes'] as $nt) echo '<p class="note">' . h($nt) . '</p>'; ?>
<?php foreach ($ST['tables'] as $t) echo str_replace(['<td>not recorded</td>', '<td class="n">not recorded</td>'], ['<td class="nr">not recorded</td>', '<td class="n nr">not recorded</td>'], table_html($t, $q, $fmt)); ?>
<?php endif; ?>

<div class="how"><h3>How to read this page</h3>
<p><b>Visit:</b> page views with the same origin (same site, landing page, campaign parameters and referring site) less than 30 minutes apart. The site does not use cookies or any identifier for these statistics, so two people who arrive the same way within 30 minutes count as one visit; the real number of people can be a little higher.</p>
<p><b>Removed as automated:</b> visits from ad-tech, monitoring and scanner referrers, and visits with three or more pages in the same second. Hits from user agents containing "bot" are refused when they arrive. <b>Our own visits and tests:</b> visits coming from Render previews or test campaigns, and requests sent from UltraPixel email addresses; the switch at the top removes them.</p>
<p><b>Time and screens:</b> each page sends, when it is closed or hidden, how many seconds it was visible and how far down it was read (one screen = the height of the visitor's window). Time per visit = all measured page time divided by visits. Without cookies, like the rest.</p>
<p><b>ultrapixel.it and ultrapixel.fr:</b> both sites send their visits and requests to the same statistics; the menu at the top shows both together or one at a time. A visit counts as ultrapixel.fr when its pages are in French (French pages are only on ultrapixel.fr).</p>
<p><b>Why the numbers differ from Google Analytics:</b> Analytics only counts visitors who accept the cookie banner (about 4 in 10). These statistics count every visit without cookies, so they are higher. Google Ads counts clicks; some clicks never load the page or leave before it loads, so Ads clicks are higher than Ads visits here.</p>
<p>Totals only: this page never shows names, email addresses, phone numbers, message texts, uploaded files or label texts, and it cannot change anything on the site or the studio.</p>
<details><summary>Login log</summary><pre><?php $lf = data_file('logins.log'); echo h(is_file($lf) ? implode('', array_slice(file($lf), -30)) : 'No logins recorded.'); ?></pre></details></div>
</main>
<script nonce="<?= $nonce ?>">
document.querySelectorAll('table.sort').forEach(function(t){
  var hs=t.tHead.rows[0].cells;
  [].forEach.call(hs,function(th,i){
    var b=t.tBodies[0];
    th.addEventListener('click',function(){
      var asc=!th.classList.contains('asc');[].forEach.call(hs,function(x){x.classList.remove('asc','desc')});th.classList.add(asc?'asc':'desc');
      var num=function(s){var v=parseFloat(s.replace(/[,%]/g,''));return isNaN(v)?null:v};
      var rows=[].slice.call(b.rows).sort(function(x,y){var a=x.cells[i].textContent,c=y.cells[i].textContent,na=num(a),nc=num(c);
        var r=(na!==null&&nc!==null)?na-nc:a.localeCompare(c);return asc?r:-r});
      rows.forEach(function(r){b.appendChild(r)});
    });
  });
});
var own=document.querySelector('input[name=own][type=checkbox]'),own0=document.getElementById('own0');
function syncOwn(){own0.disabled=own.checked}own.addEventListener('change',syncOwn);syncOwn();
</script>
</body></html>
<?php
function login_page(string $msg, string $csrf, string $nonce): void { ?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>Sign in</title>
<style nonce="<?= $nonce ?>">body{font:15px/1.4 system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#fff;color:#15171a}
form{width:min(320px,90vw);display:grid;gap:10px}input{font:inherit;padding:9px;border:1px solid #c9cdd1;border-radius:6px}button{font:inherit;padding:9px;border:0;border-radius:6px;background:#2f5bd3;color:#fff}p{color:#b3261e;margin:0}h1{font-size:18px;margin:0 0 6px}</style></head>
<body><form method="post"><h1>Sign in</h1><?php if ($msg) echo '<p>' . h($msg) . '</p>'; ?>
<input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="a" value="in">
<input name="u" autocomplete="username" placeholder="User name" required aria-label="User name"><input name="p" type="password" autocomplete="current-password" placeholder="Password" required aria-label="Password">
<button>Sign in</button></form></body></html>
<?php }
function setup_page(string $csrf, string $nonce, string $hash = '', string $msg = ''): void { ?>
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>Set up</title>
<style nonce="<?= $nonce ?>">body{font:15px/1.45 system-ui,sans-serif;max-width:560px;margin:40px auto;padding:0 16px;color:#15171a}input,textarea{font:inherit;padding:9px;border:1px solid #c9cdd1;border-radius:6px;width:100%}
button{font:inherit;padding:9px 14px;border:0;border-radius:6px;background:#2f5bd3;color:#fff}form{display:grid;gap:10px}.e{color:#b3261e}code{background:#f3f4f5;padding:1px 4px}textarea{height:70px;font-family:monospace}</style></head><body>
<h1>Set the password</h1>
<?php if ($hash): ?><p>Copy this line into <code>config.php</code> in place of <code>'hash' =&gt; ''</code>, save, and reload this page. Nothing has been stored.</p>
<textarea readonly><?= h("'hash' => '" . $hash . "',") ?></textarea>
<?php else: ?><p>The page is closed until a password is set. Type the password you want (at least 14 characters): this page turns it into a code to paste into <code>config.php</code>. It stores nothing.</p>
<?php if ($msg) echo '<p class="e">' . h($msg) . '</p>'; ?>
<form method="post"><input type="hidden" name="csrf" value="<?= h($csrf) ?>"><input type="hidden" name="a" value="hash"><input name="p" type="password" autocomplete="new-password" placeholder="New password" required minlength="14" aria-label="New password"><button>Create the code</button></form>
<?php endif; ?></body></html>
<?php }
