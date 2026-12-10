"""生成服务端 AI 代理 ai.php / ai_config.php（UTF-8 无 BOM）。"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "server" / "api"
OUT.mkdir(parents=True, exist_ok=True)

CONFIG = """<?php
// JiaMCL 内置 AI 助手 —— 服务器端配置（只有这里需要填一次 Key，玩家不用填）
// 以智谱 GLM-4-Flash（免费）为例：注册 https://open.bigmodel.cn 后创建 API Key
// 其它 OpenAI 兼容服务（硅基流动 / DeepSeek / Moonshot 等）改 AI_BASE 和 AI_MODEL 即可
define('AI_KEY',   '');                                   // ← 把 Key 填在这两个引号中间
define('AI_BASE',  'https://open.bigmodel.cn/api/paas/v4'); // 接口根地址（不带 /chat/completions）
define('AI_MODEL', 'glm-4-flash');                          // 模型名
define('AI_TIMEOUT', 40);                                   // 秒
"""

AI_PHP = """<?php
// JiaMCL 内置 AI 助手代理：接收 {messages:[...]}，转发到服务器配置的模型
// 玩家端不持有任何 Key。放在 /jiamc/ai.php，与 ai_config.php 同目录。
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Headers: Content-Type');
header('Access-Control-Allow-Methods: POST, GET, OPTIONS');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { http_response_code(204); exit; }

function jout($arr, $code = 200) {
    http_response_code($code);
    echo json_encode($arr, JSON_UNESCAPED_UNICODE);
    exit;
}

$cfgFile = __DIR__ . '/ai_config.php';
if (!is_file($cfgFile)) jout(['ok' => false, 'error' => 'ai_config.php 缺失'], 500);
require_once $cfgFile;

if (!defined('AI_KEY') || AI_KEY === '') {
    jout(['ok' => false, 'error' => '服务器还没配置 AI Key，请管理员在 ai_config.php 里填写']);
}

$raw = file_get_contents('php://input');
$in = json_decode($raw ?: '{}', true);
if (!is_array($in)) $in = [];

$messages = $in['messages'] ?? null;
if (!is_array($messages) || !$messages) {
    jout(['ok' => false, 'error' => 'messages 为空'], 400);
}

// 只保留 role/content，防注入其它字段；限制条数与长度
$clean = [];
foreach (array_slice($messages, -10) as $m) {
    if (!is_array($m)) continue;
    $role = $m['role'] ?? 'user';
    if (!in_array($role, ['system', 'user', 'assistant'], true)) $role = 'user';
    $content = is_string($m['content'] ?? null) ? $m['content'] : '';
    $content = mb_substr($content, 0, 1200, 'UTF-8');
    if ($content === '') continue;
    $clean[] = ['role' => $role, 'content' => $content];
}
if (!$clean) jout(['ok' => false, 'error' => 'messages 内容为空'], 400);

$payload = json_encode([
    'model'       => AI_MODEL,
    'messages'    => $clean,
    'temperature' => 0.6,
    'stream'      => false,
], JSON_UNESCAPED_UNICODE);

$url = rtrim(AI_BASE, '/') . '/chat/completions';
$ch = curl_init($url);
curl_setopt_array($ch, [
    CURLOPT_POST           => true,
    CURLOPT_POSTFIELDS     => $payload,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT        => (int) AI_TIMEOUT,
    CURLOPT_CONNECTTIMEOUT => 10,
    CURLOPT_SSL_VERIFYPEER => false,
    CURLOPT_SSL_VERIFYHOST => false,
    CURLOPT_HTTPHEADER     => [
        'Content-Type: application/json',
        'Authorization: Bearer ' . AI_KEY,
    ],
]);
$body = curl_exec($ch);
$code = (int) curl_getinfo($ch, CURLINFO_HTTP_CODE);
$cerr = curl_error($ch);
curl_close($ch);

if ($body === false) {
    jout(['ok' => false, 'error' => '上游连接失败: ' . $cerr], 502);
}

$d = json_decode($body, true);
if (!is_array($d)) {
    jout(['ok' => false, 'error' => '上游返回非 JSON (HTTP ' . $code . ')'], 502);
}
if ($code >= 400) {
    $msg = $d['error']['message'] ?? ($d['message'] ?? ('HTTP ' . $code));
    jout(['ok' => false, 'error' => '上游错误: ' . mb_substr((string) $msg, 0, 160, 'UTF-8')], 502);
}

$text = '';
if (isset($d['choices'][0]['message']['content'])) {
    $text = $d['choices'][0]['message']['content'];
    if (is_array($text)) {   // 智谱部分模型返回分段数组
        $parts = [];
        foreach ($text as $p) { if (isset($p['text'])) $parts[] = $p['text']; }
        $text = implode('', $parts);
    }
} elseif (isset($d['choices'][0]['text'])) {
    $text = $d['choices'][0]['text'];
}
$text = trim((string) $text);

if ($text === '') jout(['ok' => false, 'error' => '模型返回空内容'], 502);

jout(['ok' => true, 'text' => $text, 'model' => AI_MODEL]);
"""

PING_ADD = """<?php
// AI 代理自检：访问 /jiamc/ai_ping.php 看是否就绪
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
$cfg = __DIR__ . '/ai_config.php';
$ok = is_file($cfg);
$key = false;
if ($ok) { require_once $cfg; $key = defined('AI_KEY') && AI_KEY !== ''; }
echo json_encode(['ok' => $ok && $key, 'config' => $ok, 'key' => $key,
                  'model' => defined('AI_MODEL') ? AI_MODEL : null], JSON_UNESCAPED_UNICODE);
"""

for name, txt in (("ai.php", AI_PHP), ("ai_config.php", CONFIG), ("ai_ping.php", PING_ADD)):
    p = OUT / name
    p.write_text(txt, "utf-8", newline="\n")
    b = p.read_bytes()
    assert not b.startswith(b"\xef\xbb\xbf"), name + " 带 BOM"
    print("写入", p, len(b), "字节")
