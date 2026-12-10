"""旧版本更新提示：从自建服务器拉 version.json 比对版本号。"""
import json
import time
import urllib.request

from .config import VERSION


def _ver_tuple(s: str):
    parts = []
    for p in str(s or "").replace("-", ".").split("."):
        try:
            parts.append(int(p))
        except Exception:
            parts.append(0)
    return tuple(parts + [0] * 3)[:4]


def newer(remote: str, local: str = VERSION) -> bool:
    return _ver_tuple(remote) > _ver_tuple(local)


def check(base: str, timeout: int = 6) -> dict:
    """返回 {ok, version, notes, url, force, need} 或 {ok:False, error}"""
    base = (base or "").strip().rstrip("/")
    if not base:
        return {"ok": False, "error": "还没设置服务器地址"}
    url = base + "/version.json"
    req = urllib.request.Request(
        url + ("&" if "?" in url else "?") + f"_={int(time.time())}",
        headers={"User-Agent": "JiaMCL/" + VERSION, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
        data = json.loads(body.decode("utf-8", "ignore"))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    if not isinstance(data, dict) or not data.get("version"):
        return {"ok": False, "error": "version.json 格式不对（需要 version 字段）"}
    return {
        "ok": True,
        "version": str(data.get("version")),
        "notes": str(data.get("notes") or "").replace("\\n", "\n"),
        "url": str(data.get("url") or ""),
        "force": bool(data.get("force")),
        "need": newer(str(data.get("version")), VERSION),
        "current": VERSION,
    }
