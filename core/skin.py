"""玩家头像：下载正版皮肤，裁出头像贴图并缓存。"""
import base64
import json
import time
import urllib.request

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

from .config import DATA_DIR

SKIN_DIR = DATA_DIR / "skins"
UA = "JiaMCL/1.2 (Minecraft launcher)"
PROFILE_URL = "https://sessionserver.mojang.com/session/minecraft/profile/{uuid}"


def _fetch(url: str, timeout=15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _skin_url_from_profile(uuid: str, api_root: str = "") -> str:
    url = PROFILE_URL.format(uuid=uuid)
    if api_root:
        url = api_root.rstrip("/") + "/sessionserver/session/minecraft/profile/" + uuid
    raw = _fetch(url)
    data = json.loads(raw.decode("utf-8", "replace"))
    for prop in data.get("properties") or []:
        try:
            payload = json.loads(base64.b64decode(prop.get("value", "")).decode("utf-8"))
        except Exception:
            continue
        url = ((payload.get("textures") or {}).get("SKIN") or {}).get("url")
        if url:
            return url
    return ""


def crop_head(skin: QImage, size: int = 128) -> QImage:
    """裁出玩家正脸（8,8 的 8×8 面部），像素级放大，戴帽层只叠加不透明像素。"""
    if skin.width() < 16 or skin.height() < 16:
        return QImage()
    src = skin.convertToFormat(QImage.Format_ARGB32)
    face = src.copy(8, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
    # 帽子/眼镜层：只在明显不透明处叠加，避免整张脸被半透明白罩糊掉
    if src.width() >= 48 and src.height() >= 16:
        hat = src.copy(40, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
        for y in range(8):
            for x in range(8):
                c = hat.pixelColor(x, y)
                if c.alpha() >= 200:
                    face.setPixelColor(x, y, c)
    return face.scaled(size, size, Qt.IgnoreAspectRatio, Qt.FastTransformation)


def ensure_head(uuid: str, name: str = "", skin_url: str = "", max_age_days=7,
                api_root: str = "") -> str:
    """返回头像 PNG 路径；拿不到时返回空串。"""
    if not uuid:
        return ""
    SKIN_DIR.mkdir(parents=True, exist_ok=True)
    path = SKIN_DIR / f"{uuid}_face.png"
    if path.exists() and time.time() - path.stat().st_mtime < max_age_days * 86400:
        return str(path)

    urls = []
    if skin_url:
        urls.append(skin_url)
    try:
        official = _skin_url_from_profile(
            uuid.replace("-", "") if not api_root else uuid, api_root)
        if official:
            urls.append(official)
    except Exception:
        pass
    urls.append(f"https://minotar.net/skin/{uuid}")

    for url in urls:
        try:
            img = QImage.fromData(_fetch(url))
        except Exception:
            continue
        if img.isNull():
            continue
        head = crop_head(img)
        if head.isNull():
            continue
        if head.save(str(path), "PNG"):
            return str(path)
    # 最后兜底：直接用头像服务的成品图
    try:
        raw = _fetch(f"https://mc-heads.net/avatar/{uuid}/96")
        img = QImage.fromData(raw)
        if not img.isNull() and img.save(str(path), "PNG"):
            return str(path)
    except Exception:
        pass
    return ""