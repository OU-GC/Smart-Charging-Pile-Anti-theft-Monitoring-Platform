<?php
// ---------------------------------------------------------------------------
// 資料庫連線設定範例
//
// 使用方式：
//   1. 將本檔複製為 config.php
//   2. 填入你自己的資料庫連線資訊
//
// 注意：config.php 已被 .gitignore 排除，不會上傳到 GitHub，
//       請勿把真實帳號密碼寫進本範例檔。
// ---------------------------------------------------------------------------

return [
    'db_host'    => getenv('DB_HOST')    ?: '127.0.0.1',
    'db_port'    => getenv('DB_PORT')    ?: '3306',
    'db_name'    => getenv('DB_NAME')    ?: 'ganai_database',
    'db_user'    => getenv('DB_USER')    ?: 'root',
    'db_pass'    => getenv('DB_PASS')    ?: 'YOUR_DB_PASSWORD',
    'db_charset' => getenv('DB_CHARSET') ?: 'utf8mb4',
];
