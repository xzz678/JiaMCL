"""JiaMC 自有账号：调 VPS 上的 api/login|register|me，token 存本地配置。"""
import json
import time
import urllib.error
import urllib.request

from .config import cfg


def _post(url, payload, token=""):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    req.add_header("User-Agent", "JiaMCL")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        try:
            raw = e.read()
        except Exception:
            return {"ok": False, "error": f"HTTP {e.code}"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    try:
        data = json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        return {"ok": False, "error": "服务器返回的不是 JSON"}
    if not isinstance(data, dict):
        return {"ok": False, "error": "服务器返回格式不对"}
    return data


def api_base() -> str:
    return (cfg.get("server_base") or "").strip().rstrip("/")


def login(username: str, password: str) -> dict:
    base = api_base()
    if not base:
        return {"ok": False, "error": "还没设置服务器地址（设置 → 服务器与服务）"}
    res = _post(base + "/api/login.php", {"username": username, "password": password})
    if res.get("ok"):
        save_session(res)
    return res


def register(username: str, password: str, email: str = "") -> dict:
    base = api_base()
    if not base:
        return {"ok": False, "error": "还没设置服务器地址（设置 → 服务器与服务）"}
    res = _post(base + "/api/register.php",
                {"username": username, "password": password, "email": email})
    if res.get("ok"):
        save_session(res)
    return res


def save_session(res: dict):
    user = res.get("user") or {}
    cfg["site_account"] = {
        "username": user.get("username") or user.get("name") or "",
        "id": user.get("id") or 0,
        "token": res.get("token") or "",
        "email": user.get("email") or "",
        "time": int(time.time()),
    }
    cfg.save()


def current() -> dict:
    return dict(cfg.get("site_account") or {})


def is_logged_in() -> bool:
    a = current()
    return bool(a.get("token") and a.get("username"))


def verify() -> dict:
    """用 token 调 me 校验是否还有效。"""
    base = api_base()
    a = current()
    if not base or not a.get("token"):
        return {"ok": False, "error": "未登录"}
    return _post(base + "/api/me.php", {}, token=a["token"])


def logout():
    cfg["site_account"] = {}
    cfg.save()
