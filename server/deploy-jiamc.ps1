# ============================================================
#  JiaMCL 服务端一键部署（在 VPS 上运行）
#  做三件事：建目录+写文件 → 导入 users 表 → 打印验证地址
#  用法：右键「使用 PowerShell 运行」，或
#        powershell -ExecutionPolicy Bypass -File deploy-jiamc.ps1
# ============================================================

$ErrorActionPreference = 'Stop'

function Ask($tip, $default) {
    $v = Read-Host "$tip [$default]"
    if ([string]::IsNullOrWhiteSpace($v)) { return $default }
    return $v.Trim()
}

Write-Host "==== JiaMCL 服务端部署 ====" -ForegroundColor Cyan
Write-Host "网站根目录请填到子目录 jiamc 为止，脚本会自动建。" -ForegroundColor DarkGray

$root  = Ask "部署目录(网页可访问的目录)" "D:\wwwroot\jiamc"
$dbHost= Ask "MySQL 地址" "127.0.0.1"
$dbName= Ask "数据库名" "jiamc"
$dbUser= Ask "数据库用户名" "jiamc"
$dbPass= Ask "数据库密码(面板创建数据库时生成的)" ""
while ([string]::IsNullOrWhiteSpace($dbPass)) { $dbPass = Read-Host "数据库密码不能为空，请再输一次" }

$ver   = Ask "对外发布的最新版本号" "1.6.4"
$dlUrl = Ask "下载地址(点更新后跳转的网址)" "http://m.jiamc.cc:35164/"

# ---------- 1. 建目录 ----------
$apiDir = Join-Path $root 'api'
New-Item -ItemType Directory -Force -Path $apiDir | Out-Null
Write-Host "目录已就绪：$root" -ForegroundColor Green

# ---------- 2. 写文件（UTF-8 无 BOM，防 PHP 头错误）----------
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-Text($path, $text) {
    [System.IO.File]::WriteAllText($path, $text, $utf8)
    Write-Host "  写出 $(Split-Path $path -Leaf)" -ForegroundColor DarkGray
}

# version.json
$versionJson = @"
{
  "version": "$ver",
  "notes": "1. 新增本地音乐播放器与封面\n2. 新增 QQ 音乐在线播放\n3. 修复若干问题",
  "url": "$dlUrl",
  "force": false
}
"@
Write-Text (Join-Path $root 'version.json') $versionJson

# api/config.php
$cfg = @"
<?php
// 数据库配置（由部署脚本生成）
define('DB_HOST', '$dbHost');
define('DB_NAME', '$dbName');
define('DB_USER', '$dbUser');
define('DB_PASS', '$dbPass');

header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Headers: Content-Type, Authorization');
header('Access-Control-Allow-Methods: POST, GET, OPTIONS');
if (`$_SERVER['REQUEST_METHOD'] === 'OPTIONS') { exit; }

function db(): PDO {
    static `$pdo = null;
    if (`$pdo === null) {
        `$pdo = new PDO(
            'mysql:host=' . DB_HOST . ';dbname=' . DB_NAME . ';charset=utf8mb4',
            DB_USER, DB_PASS,
            [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
             PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]
        );
    }
    return `$pdo;
}

function out(`$arr, `$code = 200) {
    http_response_code(`$code);
    echo json_encode(`$arr, JSON_UNESCAPED_UNICODE);
    exit;
}

function body(): array {
    `$raw = file_get_contents('php://input');
    `$j = json_decode(`$raw, true);
    return is_array(`$j) ? `$j : [];
}

function bearer(): string {
    `$h = '';
    if (isset(`$_SERVER['HTTP_AUTHORIZATION'])) `$h = `$_SERVER['HTTP_AUTHORIZATION'];
    elseif (function_exists('getallheaders')) {
        foreach (getallheaders() as `$k => `$v) {
            if (strtolower(`$k) === 'authorization') `$h = `$v;
        }
    }
    return trim(str_ireplace('Bearer', '', `$h));
}
"@
Write-Text (Join-Path $apiDir 'config.php') $cfg

# api/register.php
$reg = @"
<?php
require __DIR__ . '/config.php';

if (`$_SERVER['REQUEST_METHOD'] !== 'POST') out(['ok' => false, 'error' => '只支持 POST'], 405);

`$b = body();
`$u = trim((string)(`$b['username'] ?? ''));
`$p = (string)(`$b['password'] ?? '');
`$e = trim((string)(`$b['email'] ?? ''));

if (`$u === '' || `$p === '') out(['ok' => false, 'error' => '用户名和密码都不能为空']);
if (mb_strlen(`$u) < 2 || mb_strlen(`$u) > 16) out(['ok' => false, 'error' => '用户名 2~16 个字符']);
if (!preg_match('/^[\x{4e00}-\x{9fa5}A-Za-z0-9_]+/u', `$u)) out(['ok' => false, 'error' => '用户名只能中文、字母、数字、下划线']);
if (strlen(`$p) < 6) out(['ok' => false, 'error' => '密码至少 6 位']);

`$db = db();
try {
    `$st = `$db->prepare('SELECT id FROM users WHERE username = ?');
    `$st->execute([`$u]);
    if (`$st->fetch()) out(['ok' => false, 'error' => '这个用户名已经被注册了']);
} catch (Throwable `$ex) {
    out(['ok' => false, 'error' => '数据库连不上：' . `$ex->getMessage()], 500);
}

`$hash = password_hash(`$p, PASSWORD_DEFAULT);
`$token = bin2hex(random_bytes(24));
`$now = time();
try {
    `$st = `$db->prepare('INSERT INTO users (username, password_hash, email, token, created_at, last_login) VALUES (?,?,?,?,?,?)');
    `$st->execute([`$u, `$hash, `$e, `$token, `$now, `$now]);
} catch (Throwable `$ex) {
    out(['ok' => false, 'error' => '写入失败：' . `$ex->getMessage()], 500);
}

out(['ok' => true, 'token' => `$token, 'user' => [
    'id' => (int)`$db->lastInsertId(), 'username' => `$u, 'email' => `$e,
]]);
"@
Write-Text (Join-Path $apiDir 'register.php') $reg

# api/login.php
$login = @"
<?php
require __DIR__ . '/config.php';

if (`$_SERVER['REQUEST_METHOD'] !== 'POST') out(['ok' => false, 'error' => '只支持 POST'], 405);

`$b = body();
`$u = trim((string)(`$b['username'] ?? ''));
`$p = (string)(`$b['password'] ?? '');
if (`$u === '' || `$p === '') out(['ok' => false, 'error' => '用户名和密码都不能为空']);

`$db = db();
`$st = `$db->prepare('SELECT id, username, password_hash, email FROM users WHERE username = ?');
`$st->execute([`$u]);
`$row = `$st->fetch();
if (!`$row) out(['ok' => false, 'error' => '用户名或密码错误']);
if (!password_verify(`$p, `$row['password_hash'])) out(['ok' => false, 'error' => '用户名或密码错误']);

`$token = bin2hex(random_bytes(24));
`$db->prepare('UPDATE users SET token = ?, last_login = ? WHERE id = ?')
   ->execute([`$token, time(), `$row['id']]);

out(['ok' => true, 'token' => `$token, 'user' => [
    'id' => (int)`$row['id'], 'username' => `$row['username'], 'email' => `$row['email'],
]]);
"@
Write-Text (Join-Path $apiDir 'login.php') $login

# api/me.php
$me = @"
<?php
require __DIR__ . '/config.php';

`$token = bearer();
if (`$token === '') out(['ok' => false, 'error' => '没带 token'], 401);

`$db = db();
`$st = `$db->prepare('SELECT id, username, email, created_at, last_login FROM users WHERE token = ?');
`$st->execute([`$token]);
`$row = `$st->fetch();
if (!`$row) out(['ok' => false, 'error' => '登录已失效，重新登录'], 401);

out(['ok' => true, 'user' => [
    'id' => (int)`$row['id'], 'username' => `$row['username'], 'email' => `$row['email'],
    'created_at' => (int)`$row['created_at'], 'last_login' => (int)`$row['last_login'],
]]);
"@
Write-Text (Join-Path $apiDir 'me.php') $me

# api/db.sql
$sql = @"
CREATE TABLE IF NOT EXISTS ``users`` (
  ``id`` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  ``username`` VARCHAR(32) NOT NULL,
  ``password_hash`` VARCHAR(255) NOT NULL,
  ``email`` VARCHAR(120) NOT NULL DEFAULT '',
  ``token`` CHAR(48) NOT NULL DEFAULT '',
  ``created_at`` INT UNSIGNED NOT NULL DEFAULT 0,
  ``last_login`` INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (``id``),
  UNIQUE KEY ``uk_username`` (``username``)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"@
Write-Text (Join-Path $apiDir 'db.sql') $sql

# api/ping.php —— 用来排查 PHP / 数据库是否通
$ping = @"
<?php
require __DIR__ . '/config.php';
`$ok = true; `$msg = 'ok';
try { db()->query('SELECT 1'); } catch (Throwable `$e) { `$ok = false; `$msg = `$e->getMessage(); }
out(['ok' => `$ok, 'php' => PHP_VERSION, 'db' => `$msg]);
"@
Write-Text (Join-Path $apiDir 'ping.php') $ping

# ---------- 3. 导入建表 ----------
Write-Host "`n正在导入 users 表..." -ForegroundColor Cyan
$mysql = Get-ChildItem 'C:\','D:\' -Recurse -Filter mysql.exe -ErrorAction SilentlyContinue |
         Where-Object { $_.FullName -notlike '*\Backup\*' } | Select-Object -First 1
if ($mysql) {
    $sqlPath = Join-Path $apiDir 'db.sql'
    & $mysql.FullName -h $dbHost -u $dbUser "-p$dbPass" $dbName -e "source $sqlPath"
    if ($LASTEXITCODE -eq 0) { Write-Host "建表完成" -ForegroundColor Green }
    else { Write-Host "建表失败，请到面板『数据库』→ 管理(phpMyAdmin) 手动导入 api\db.sql" -ForegroundColor Yellow }
} else {
    Write-Host "没找到 mysql.exe，请到面板『数据库』→ 管理(phpMyAdmin) 导入 api\db.sql" -ForegroundColor Yellow
}

# ---------- 4. 自检 ----------
Write-Host "`n==== 检查 PHP ====" -ForegroundColor Cyan
$phpExe = Get-ChildItem 'C:\','D:\' -Recurse -Filter php.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if ($phpExe) {
    Write-Host ("PHP 已安装：" + (& $phpExe.FullName -v)) -ForegroundColor Green
} else {
    Write-Host "没检测到 php.exe —— 如果站点没装 PHP，账号接口无法运行，去『软件商店』装 PHP 8.x 再给站点选上 PHP 版本" -ForegroundColor Red
}

Write-Host "`n==== 下一步 ====" -ForegroundColor Cyan
Write-Host "1) 浏览器打开: $dlUrl/version.json  能出 JSON 就成功"
Write-Host "2) 浏览器打开: $dlUrl/api/ping.php  {\"ok\":true} 才是数据库也通了"
Write-Host "3) 启动器 设置 → 服务器与服务 → 服务端地址 填:"
Write-Host ("   " + $dlUrl.TrimEnd('/')) -ForegroundColor Yellow
Write-Host "`n完成。" -ForegroundColor Green
