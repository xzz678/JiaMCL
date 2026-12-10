"""局域网联机辅助：从日志里识别开放的局域网房间，给出可连接地址。"""
import re
import socket
import time
from pathlib import Path

from . import instances
from .config import cfg

LAN_PATTERNS = [
    re.compile(r"Started serving on (\d{2,5})"),
    re.compile(r"Local game hosted on port (\d{2,5})"),
    re.compile(r"Opened to LAN.*?port[^0-9]*(\d{2,5})", re.IGNORECASE),
]


def game_dir() -> Path:
    inst = instances.current()
    if inst:
        p = instances.instance_dir(inst)
        if p:
            return p
    return Path(cfg.game_dir)


def local_ip() -> str:
    """拿本机在局域网里的 IPv4（不发包，只借路由表）。"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.3)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def lan_room():
    """返回 {"port": int, "address": str, "ago": str} 或 None。"""
    log = game_dir() / "logs" / "latest.log"
    if not log.exists():
        return None
    try:
        text = log.read_text("utf-8", "replace")
    except Exception:
        return None
    port = 0
    for line in text.splitlines()[-4000:]:
        for pat in LAN_PATTERNS:
            m = pat.search(line)
            if m:
                port = int(m.group(1))
    if not port:
        return None
    mtime = log.stat().st_mtime
    minutes = max(0, int((time.time() - mtime) / 60))
    ago = "刚刚" if minutes < 1 else f"{minutes} 分钟前"
    return {"port": port, "address": f"{local_ip()}:{port}", "ago": ago}


def status() -> dict:
    room = lan_room()
    return {"ip": local_ip(), "room": room,
            "version": (instances.current() or {}).get("version") or cfg.get("last_version") or ""}


TIPS = [
    ("同一个 Wi-Fi 下", "朋友在「多人游戏 → 直接连接」里输入上面的地址即可进服。"),
    ("跨网络", "需要内网穿透：把本机 TCP 端口映射出去，或用 ZeroTier / Tailscale 组一个虚拟局域网。"),
    ("防火墙", "第一次开房时 Windows 可能弹窗，记得允许 Java 通过专用网络。"),
    ("正版验证", "服务端 online-mode=true 时，朋友必须用正版账号登录 JiaMCL。"),
]