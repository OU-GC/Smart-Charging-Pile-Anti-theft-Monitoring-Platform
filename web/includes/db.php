<?php
// ---------------------------------------------------------------------------
// Shared database connection
// Creates a PDO connection from config.php (copied from config.example.php).
// ---------------------------------------------------------------------------

$configPath = __DIR__ . '/config.php';
if (!file_exists($configPath)) {
    die('找不到 config.php，請先將 config.example.php 複製為 config.php 並填入連線資訊。');
}

$config = require $configPath;

$dsn = "mysql:host={$config['db_host']};port={$config['db_port']};dbname={$config['db_name']};charset={$config['db_charset']}";

try {
    $db = new PDO($dsn, $config['db_user'], $config['db_pass']);
    $db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
} catch (PDOException $e) {
    die('連線失敗: ' . $e->getMessage());
}
