<?php
require __DIR__ . '/config.php';

$token = bearer();
if ($token === '') out(['ok' => false, 'error' => '没带 token'], 401);

$db = db();
$st = $db->prepare('SELECT id, username, email, created_at, last_login FROM users WHERE token = ?');
$st->execute([$token]);
$row = $st->fetch();
if (!$row) out(['ok' => false, 'error' => '登录已失效，重新登录'], 401);

out(['ok' => true, 'user' => [
    'id' => (int)$row['id'], 'username' => $row['username'], 'email' => $row['email'],
    'created_at' => (int)$row['created_at'], 'last_login' => (int)$row['last_login'],
]]);
