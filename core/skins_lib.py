"""皮肤库：导入、预览、应用到正版账号，以及游戏截图管理。"""
import json
import shutil
import time
import urllib.error
import urllib.request

from .plat import open_path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from . import instances
from .config import DATA_DIR, cfg
from .skin import crop_head

LIB = DATA_DIR / "skin_library"


def _ensure() -> None:
    LIB.mkdir(parents=True, exist_ok=True)


def list_skins() -> list:
    _ensure()
    out = []
    for p in sorted(LIB.glob("*.png"), key=lambda x: x.stat().st_mtime, reverse=True):
        side = "unknown"
        try:
            img = QImage(str(p))
            if not img.isNull():
                side = "slim" if img.width() == 64 and img.height() == 64 else "classic"
        except Exception:
            pass
        out.append({"path": str(p), "name": p.stem, "added": int(p.stat().st_mtime),
                    "variant": side, "head": head_preview(str(p))})
    return out


def head_preview(path: str) -> str:
    """生成皮肤头部预览（缓存）。"""
    src = QImage(path)
    if src.isNull():
        return ""
    cache = DATA_DIR / "skins_lib_head"
    cache.mkdir(parents=True, exist_ok=True)
    out = cache / (str(abs(hash(path))) + ".png")
    if not out.exists():
        head = crop_head(src)
        if head.isNull():
            return ""
        head.save(str(out), "PNG")
    return str(out)


def import_skin(path: str) -> str:
    src = QImage(path)
    if src.isNull():
        raise RuntimeError("不是有效的图片")
    if src.width() < 64 or src.height() < 32:
        raise RuntimeError("皮肤图尺寸不对，需要 64x64 或 64x32")
    _ensure()
    name = f"{time.strftime('%Y%m%d-%H%M%S')}"
    dest = LIB / f"{name}.png"
    shutil.copy2(path, dest)
    return str(dest)


def remove_skin(path: str) -> None:
    try:
        __import__("pathlib").Path(path).unlink()
    except Exception:
        pass


def upload_to_account(path: str, variant: str = "classic", on_log=None) -> dict:
    """把皮肤上传到正版账号（需要有效的 Minecraft access token）。"""
    from . import auth

    log = on_log or (lambda *_: None)
    acc = auth.ensure_valid() if auth.is_logged_in() else {}
    token = (acc or {}).get("access_token") or (cfg.get("account") or {}).get("access_token")
    if not token:
        raise RuntimeError("需要先登录微软正版账号")
    image = QImage(path)
    if image.isNull():
        raise RuntimeError("读不到皮肤文件")

    boundary = "----JiaMCLBoundary7MA4YWxkTrZu0gW"
    with open(path, "rb") as f:
        data = f.read()
    body = b""
    body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"variant\"\r\n\r\n{variant}\r\n".encode()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
             f"filename=\"skin.png\"\r\nContent-Type: image/png\r\n\r\n").encode()
    body += data + b"\r\n"
    body += f"--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        "https://api.minecraftservices.com/minecraft/profile/skins",
        data=body,
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}",
                 "User-Agent": "JiaMCL/1.2"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            info = json.loads(r.read().decode("utf-8", "replace"))
        log("[皮肤] 上传成功")
        return info
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", "replace")[:200]
        raise RuntimeError(f"上传被拒绝（HTTP {e.code}）：{body_text}")
    except Exception as e:
        raise RuntimeError(f"上传失败：{e}")


def current_skin_url() -> str:
    return (cfg.get("account") or {}).get("skin") or ""


# ------------------------------------------------------------------ 截图
def shot_dir():
    inst = instances.current()
    base = instances.instance_dir(inst) if inst else None
    from pathlib import Path
    base = Path(base) if base else Path(cfg.game_dir)
    d = base / "screenshots"
    d.mkdir(parents=True, exist_ok=True)
    return d


def list_shots(limit: int = 60) -> list:
    d = shot_dir()
    files = [p for p in d.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"path": str(p), "name": p.name, "mtime": int(p.stat().st_mtime),
             "size": p.stat().st_size} for p in files[:limit]]


def open_shot(path: str) -> None:
    import os
    try:
        open_path(path)
    except Exception:
        pass


def open_shot_dir() -> str:
    import os
    d = shot_dir()
    try:
        open_path(d)
    except Exception:
        pass
    return str(d)