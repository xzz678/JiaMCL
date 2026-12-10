<?php
require __DIR__ . '/config.php';

$ok = true; $msg = 'ok';
try { db()->query('SELECT 1'); } catch (Throwable $e) { $ok = false; $msg = $e->getMessage(); }
out(['ok' => $ok, 'php' => PHP_VERSION, 'db' => $msg]);
