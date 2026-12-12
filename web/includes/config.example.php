<?php
// ---------------------------------------------------------------------------
// Database connection settings (example)
//
// Usage:
//   1. Copy this file to config.php
//   2. Fill in your own connection details
//
// Each value is taken from the environment variable shown, if it is set.
// config.php is excluded by .gitignore and never committed;
// do not put real credentials in this example file.
// ---------------------------------------------------------------------------

return [
    'db_host'    => getenv('DB_HOST')    ?: '127.0.0.1',
    'db_port'    => getenv('DB_PORT')    ?: '3306',
    'db_name'    => getenv('DB_NAME')    ?: 'ganai_database',
    'db_user'    => getenv('DB_USER')    ?: 'root',
    'db_pass'    => getenv('DB_PASS')    ?: 'YOUR_DB_PASSWORD',
    'db_charset' => getenv('DB_CHARSET') ?: 'utf8mb4',
];
