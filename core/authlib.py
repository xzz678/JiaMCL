"""第三方外置登录（Yggdrasil / authlib-injector）：LittleSkin 等。

流程和 PCL 一致：
1) 用账号密码走 Yggdrasil `authenticate` 拿 accessToken + 角色 UUID；
2) 启动时给 JVM 挂 `-javaagent:authlib-injector.jar=<API Root>`，
   游戏端就会用该皮肤站鉴权、拉皮肤；
3) 启动参数里 `--username/--uuid/--accessToken` 用这套值，`--userType mojang`。
"""
import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
import uuid as _uuid
from pathlib import Path

from . import secure
from .config import DATA_DIR, cfg

# 常用外置登录站点（API Root）
PRESETS = [
    ("LittleSkin", "https://littleskin.cn/api/yggdrasil"),
    ("自建 / 其他皮肤站", ""),
]
DEFAULT_API_ROOT = PRESETS[0][1]
REGISTER_URL = "https://littleskin.cn/auth/register"

INJECTOR_LATEST = "https://authlib-injector.yushi.moe/artifact/latest.json"
INJECTOR_URL = "https://authlib-injector.yushi.moe/artifact/{v}/authlib-injector-{v}.jar"
BUILTIN_VERSION = "1.2.7"

UA = "JiaMCL/1.3 (Minecraft launcher; Windows)"
DIR = DATA_DIR / "authlib"
META_TTL = 86400


class AuthlibError(RuntimeError):
    """外置登录失败（消息已中文化）。"""


# ---------------------------------------------------------------- HTTP
def _request(url: str, data: dict = None, timeout: int = 20):
    headers = {"User-Agent": UA, "Accept": "application/json"}
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers,
                                 method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = b""
        try:
            raw = e.read()
        except Exception:
            pass
        return e.code, raw
    except Exception as e:  # noqa: BLE001
        raise AuthlibError(f"连不上皮肤站：{e}") from e


def _payload(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8", "replace") or "{}")
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _error_text(data: dict, status: int) -> str:
    err = (data.get("error") or "").strip()
    msg = (data.get("errorMessage") or "").strip()
    low = (err + " " + msg).lower()
    if ("invalid credentials" in low or "invalid password" in low
            or "incorrect" in low or "密码" in msg):
        return "账号或密码不对，注意 LittleSkin 是用「邮箱」或「角色名」登录"
    if "token" in low and ("invalid" in low or "expired" in low):
        return "登录凭证已失效，请重新登录"
    if status == 403:
        return "皮肤站拒绝了这次请求（403）：账号或密码可能不对"
    if status == 404:
        return "API 地址不对（404），LittleSkin 应填 https://littleskin.cn/api/yggdrasil"
    if status >= 500:
        return f"皮肤站服务器出错（{status}），稍后再试"
    return msg or f"请求失败（HTTP {status}）"


def normalize_root(api_root: str) -> str:
    root = (api_root or "").strip().rstrip("/")
    if not root:
        root = DEFAULT_API_ROOT
    if not root.startswith("http"):
        root = "https://" + root
    if not root.endswith("/api/yggdrasil") and "/yggdrasil" not in root:
        root = root.rstrip("/") + "/api/yggdrasil"
    return root


def server_name(api_root: str) -> str:
    root = normalize_root(api_root)
    try:
        host = root.split("//", 1)[1].split("/", 1)[0]
    except Exception:
        return "外置登录"
    host = host.replace("www.", "")
    if "littleskin" in host:
        return "LittleSkin"
    return host


# ---------------------------------------------------------------- 登录
def login(api_root: str, username: str, password: str) -> dict:
    """Yggdrasil authenticate，返回可直接入库的账号 dict。"""
    root = normalize_root(api_root)
    username = (username or "").strip()
    if not username or not password:
        raise AuthlibError("请填写账号和密码")

    status, raw = _request(root + "/authserver/authenticate", {
        "username": username,
        "password": password,
        "clientToken": _uuid.uuid4().hex,
        "agent": {"name": "Minecraft", "version": 1},
        "requestUser": True,
    })
    data = _payload(raw)
    if status >= 400 or not data.get("accessToken"):
        raise AuthlibError(_error_text(data, status))

    profile = data.get("selectedProfile") or {}
    if not profile:
        avail = data.get("availableProfiles") or []
        profile = avail[0] if avail else {}
    if not profile.get("id"):
        raise AuthlibError("这个账号还没有创建角色，请先到皮肤站新建一个角色再登录")

    return {
        "type": "authlib",
        "api_root": root,
        "server": server_name(root),
        "name": profile.get("name") or username,
        "uuid": profile.get("id"),
        "access_token": data.get("accessToken"),
        "client_token": data.get("clientToken") or "",
        "expires_at": 0,
        "xuid": "",
        "skin": "",
    }


def validate(account: dict) -> bool:
    root = normalize_root(account.get("api_root"))
    token = account.get("access_token") or ""
    if not token:
        return False
    status, raw = _request(root + "/authserver/validate", {
        "accessToken": token,
        "clientToken": account.get("client_token") or None,
    })
    return status in (200, 204)


def refresh(account: dict) -> dict:
    root = normalize_root(account.get("api_root"))
    status, raw = _request(root + "/authserver/refresh", {
        "accessToken": account.get("access_token") or "",
        "clientToken": account.get("client_token") or _uuid.uuid4().hex,
        "requestUser": True,
    })
    data = _payload(raw)
    if status >= 400 or not data.get("accessToken"):
        raise AuthlibError(_error_text(data, status))
    out = dict(account)
    out["access_token"] = data.get("accessToken")
    out["client_token"] = data.get("clientToken") or account.get("client_token") or ""
    profile = data.get("selectedProfile") or {}
    if profile.get("id"):
        out["uuid"] = profile["id"]
        out["name"] = profile.get("name") or out.get("name")
    return out


def ensure_valid(account: dict) -> dict:
    """启动前调用：先 validate，不行就 refresh 并写回配置。失败抛 AuthlibError。"""
    if not account:
        raise AuthlibError("未登录外置账号")
    try:
        if validate(account):
            return account
    except AuthlibError:
        raise
    fresh = refresh(account)
    _store(fresh)
    return fresh


def _store(account: dict) -> None:
    """把刷新后的令牌写回 cfg 与账号列表。"""
    acc = cfg.get("account") or {}
    if acc.get("uuid") == account.get("uuid"):
        acc.update({k: account.get(k) for k in
                    ("type", "name", "uuid", "access_token", "client_token",
                     "api_root", "server")})
        cfg["account"] = acc
    items = list(cfg.get("accounts") or [])
    for it in items:
        if it.get("uuid") == account.get("uuid"):
            it["access_token"] = secure.encrypt(account.get("access_token") or "")
            it["client_token"] = secure.encrypt(account.get("client_token") or "")
            it["name"] = account.get("name") or it.get("name")
    cfg["accounts"] = items
    cfg.save()


# ---------------------------------------------------------------- 皮肤
def profile_skin_url(api_root: str, uuid: str) -> str:
    root = normalize_root(api_root)
    if not uuid:
        return ""
    status, raw = _request(f"{root}/sessionserver/session/minecraft/profile/{uuid.replace('-', '')}")
    if status >= 400:
        return ""
    data = _payload(raw)
    for prop in data.get("properties") or []:
        try:
            payload = json.loads(base64.b64decode(prop.get("value", "")).decode("utf-8"))
        except Exception:
            continue
        url = ((payload.get("textures") or {}).get("SKIN") or {}).get("url")
        if url:
            return url
    return ""


# ---------------------------------------------------------------- authlib-injector
def metadata(api_root: str, use_cache: bool = True) -> dict:
    root = normalize_root(api_root)
    DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(root.encode("utf-8")).hexdigest()[:10]
    path = DIR / f"meta_{key}.json"
    if use_cache and path.exists() and time.time() - path.stat().st_mtime < META_TTL:
        try:
            return json.loads(path.read_text("utf-8"))
        except Exception:
            pass
    try:
        status, raw = _request(root)
        if status < 400:
            data = _payload(raw)
            if data:
                path.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
                return data
    except Exception:
        pass
    if path.exists():
        try:
            return json.loads(path.read_text("utf-8"))
        except Exception:
            pass
    return {}


def injector_jar(force: bool = False) -> Path:
    """返回本地 authlib-injector.jar（缺就下），失败抛 AuthlibError。"""
    DIR.mkdir(parents=True, exist_ok=True)
    jar = DIR / "authlib-injector.jar"
    if jar.exists() and not force and jar.stat().st_size > 100 * 1024:
        return jar

    urls = []
    try:
        status, raw = _request(INJECTOR_LATEST, timeout=15)
        if status < 400:
            meta = _payload(raw)
            if meta.get("download_url"):
                urls.append(meta["download_url"])
            ver = meta.get("version")
            if ver:
                urls.append(INJECTOR_URL.format(v=ver))
    except Exception:
        pass
    urls.append(INJECTOR_URL.format(v=BUILTIN_VERSION))

    last = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as resp:
                data = resp.read()
            if len(data) < 100 * 1024:
                raise RuntimeError("文件太小")
            tmp = jar.with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, jar)
            return jar
        except Exception as e:  # noqa: BLE001
            last = e
    raise AuthlibError(f"authlib-injector 下载失败：{last}")


def javaagent_args(api_root: str) -> list:
    """给 JVM 用的参数列表；失败返回 []（游戏仍能启动，只是外置鉴权失效）。"""
    try:
        jar = injector_jar()
    except Exception:
        return []
    args = [f"-javaagent:{jar}={normalize_root(api_root)}"]
    meta = metadata(api_root)
    if meta:
        try:
            blob = base64.b64encode(
                json.dumps(meta, ensure_ascii=False).encode("utf-8")).decode()
            args.append(f"-Dauthlibinjector.yggdrasil.prefetched={blob}")
        except Exception:
            pass
    return args