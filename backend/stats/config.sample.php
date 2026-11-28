<?php
// Private statistics page: copy this file to config.php in the same folder and fill it in on the server.
// config.php is never served (see .htaccess) and never goes into the repository.
return [
  // Login for this page only. Set the hash on the server with:
  //   php -r "echo password_hash('the password', PASSWORD_DEFAULT), PHP_EOL;"
  // or with the hash.php helper described in README.md. Leave it empty and the page stays closed.
  'user'       => 'marketing',
  'hash'       => '',

  // Site statistics: the same database the site backend writes to, opened read-only.
  // SQLite (default backend): the path of leads.sqlite. The file is opened with the read-only flag.
  'site_db'    => __DIR__ . '/../backend/data/leads.sqlite',
  // MySQL instead: a database user that has SELECT only (create it in cPanel > MySQL Databases).
  'site_dsn'   => '',          // e.g. 'mysql:host=localhost;dbname=zbduzvpf_ultrapixel;charset=utf8mb4'
  'site_user'  => '',
  'site_pass'  => '',

  // Studio statistics: totals served by studio.ultrapixel.it to this page only (empty = section shows "not connected").
  'studio_url' => 'https://studio.ultrapixel.it/api/stats/totali',
  'studio_key' => '',

  // Requests from these email domains, and visits from Render previews, count as "our own visits and tests".
  'own_domains' => ['ultrapixel.it', 'ultrapixel.fr', 'ultrapixel.ch'],
  'own_emails'  => ['ultrapixel.ts@gmail.com'],
];
