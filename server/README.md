# JiaMC 服务端（更新提示 + 账号登录）

放到你 VPS 网站根目录，结构长这样：

```
站点根/
├── version.json        ← 版本信息（启动器启动时拉这个）
└── api/
    ├── config.php      ← 改数据库账号密码
    ├── db.sql          ← 建表（phpMyAdmin 导入）
    ├── register.php
    ├── login.php
    └── me.php
```

## 一、更新提示（不需要数据库，10 秒就能上）

1. 把 `version.json` 上传到站点根，浏览器访问 `https://你的域名/version.json` 能看到 JSON 就算成。
2. 启动器里：设置 → 服务器与服务 → 服务器地址 填 `https://你的域名`，保存。
3. 之后每次启动 2 秒后自动比对；`version` 比当前大就弹「发现新版本」。点稍后会记住，不重复弹同一个版本。
4. 发新版时只改 `version.json` 里的 `version / notes / url` 就行，不用重启任何服务。仓库里这份由 CI 在 Release 发出后自动提交（`tools/ci_sync_version.py`），部署时拉最新即可。

字段说明：

| 字段 | 作用 |
|---|---|
| version | 新版版本号，必须大于启动器当前版本才提示 |
| notes | 更新说明，用 `\n` 换行 |
| url | 「去下载」按钮打开的地址（官网或直链） |
| force | 预留；true 时以后可做成强制更新 |

## 二、账号登录

1. MySQL 建库（比如 `jiamc`），在 phpMyAdmin 里导入 `api/db.sql`。
2. 改 `api/config.php` 顶部四个常量：DB_HOST / DB_NAME / DB_USER / DB_PASS。
3. 确认 PHP 开了 `pdo_mysql`（宝塔默认都有）。
4. 启动器里点「登录 / 注册」，注册就用用户名 + 密码，密码 `password_hash()` 存哈希，明文不落库。
5. 登录成功会拿一个 48 位 token，存在本地配置 `%APPDATA%\JiaMCL\config.json` 的 `site_account`，下次启动直接算已登录。

接口约定（想自己换后端就照这个实现）：

```
POST /api/register.php   {"username":"xx","password":"xx","email":""}
POST /api/login.php      {"username":"xx","password":"xx"}
GET  /api/me.php         Header: Authorization: Bearer <token>
返回：{"ok":true,"token":"...","user":{"id":1,"username":"..."}}
失败：{"ok":false,"error":"人话原因"}
```

## 三、注意

- 账号密码是明文从启动器发出去的，**务必给站点配 HTTPS**（宝塔一键 SSL）。纯 HTTP 只适合自己内网测试。
- 启动器只在自己进程里发请求，不走浏览器，所以 `Access-Control-Allow-Origin` 只是调试用。
- token 存本地是明文 JSON；后续要更稳可以套 DPAPI（QQ 音乐那边已经是这么做的）。
