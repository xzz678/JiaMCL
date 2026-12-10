<?php
require __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(['ok' => false, 'error' => '只支持 POST'], 405);

$b = body();
$u = trim((string)($b['username'] ?? ''));
$p = (string)($b['password'] ?? '');
$e = trim((string)($b['email'] ?? ''));

if ($u === '' || $p === '') out(['ok' => false, 'error' => '用户名和密码都不能为空']);
if (mb_strlen($u) < 2 || mb_strlen($u) > 16) out(['ok' => false, 'error' => '用户名 2~16 个字符']);
if (!preg_match('/^[\x{4e00}-\x{9fa5}A-Za-z0-9_]+$/u', $u)) out(['ok' => false, 'error' => '用户名只能中文、字母、数字、下划线']);
if (strlen($p) < 6) out(['ok' => false, 'error' => '密码至少 6 位']);

$db = db();
try {
    $st = $db->prepare('SELECT id FROM users WHERE username = ?');
    $st->execute([$u]);
    if ($st->fetch()) out(['ok' => false, 'error' => '这个用户名已经被注册了']);
} catch (Throwable $ex) {
    out(['ok' => false, 'error' => '数据库连不上：' . $ex->getMessage()], 500);
}

$hash = password_hash($p, PASSWORD_DEFAULT);
$token = bin2hex(random_bytes(24));
$now = time();
try {
    $st = $db->prepare('INSERT INTO users (username, password_hash, email, token, created_at, last_login) VALUES (?,?,?,?,?,?)');
    $st->execute([$u, $hash, $e, $token, $now, $now]);
} catch (Throwable $ex) {
    out(['ok' => false, 'error' => '写入失败：' . $ex->getMessage()], 500);
}

out(['ok' => true, 'token' => $token, 'user' => [
    'id' => (int)$db->lastInsertId(), 'username' => $u, 'email' => $e,
]]);
