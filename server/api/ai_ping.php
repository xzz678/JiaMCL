<?php
// AI 代理自检：访问 /jiamc/ai_ping.php 看是否就绪
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
$cfg = __DIR__ . '/ai_config.php';
$ok = is_file($cfg);
$key = false;
if ($ok) { require_once $cfg; $key = defined('AI_KEY') && AI_KEY !== ''; }
echo json_encode(['ok' => $ok && $key, 'config' => $ok, 'key' => $key,
                  'model' => defined('AI_MODEL') ? AI_MODEL : null], JSON_UNESCAPED_UNICODE);
