<?php
require __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(['ok' => false, 'error' => '只支持 POST'], 405);

$b = body();
$u = trim((string)($b['username'] ?? ''));
$p = (string)($b['password'] ?? '');
if ($u === '' || $p === '') out(['ok' => false, 'error' => '用户名和密码都不能为空']);

$db = db();
$st = $db->prepare('SELECT id, username, password_hash, email FROM users WHERE username = ?');
$st->execute([$u]);
$row = $st->fetch();
if (!$row) out(['ok' => false, 'error' => '用户名或密码错误']);
if (!password_verify($p, $row['password_hash'])) out(['ok' => false, 'error' => '用户名或密码错误']);

$token = bin2hex(random_bytes(24));
$db->prepare('UPDATE users SET token = ?, last_login = ? WHERE id = ?')
   ->execute([$token, time(), $row['id']]);

out(['ok' => true, 'token' => $token, 'user' => [
    'id' => (int)$row['id'], 'username' => $row['username'], 'email' => $row['email'],
]]);
