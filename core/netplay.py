"""局域网联机辅助：从日志里识别开放的房间，给出可连接地址（内网 / 公网）。"""
import ipaddress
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

# e4mc 等中继给的公网域名（如 xxx.e4mc.link）
PUBLIC_HOST_RE = re.compile(r"[a-z0-9][a-z0-9-]*\.e4mc\.link", re.IGNORECASE)
# 形如 1.2.3.4:25565 的地址
IP_PORT_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3}):(\d{2,5})\b")


def is_lan_ip(ip: str) -> bool:
    """判断 IPv4 是否为内网/回环地址。"""
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except Exception:
        return False


def _public_from_text(text: str) -> str:
    """从游戏日志里找中继公网域名；找不到再找非内网的公网 IPv4:端口。"""
    m = PUBLIC_HOST_RE.search(text)
    if m:
        return m.group(0)
    for ip, port in IP_PORT_RE.findall(text):
        if not is_lan_ip(ip):
            return f"{ip}:{port}"
    return ""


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
    """返回 {"port", "address"(内网), "public"(公网域名/地址或 ""), "ago"} 或 None。"""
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
    public = _public_from_text(text)
    mtime = log.stat().st_mtime
    minutes = max(0, int((time.time() - mtime) / 60))
    ago = "刚刚" if minutes < 1 else f"{minutes} 分钟前"
    return {"port": port, "address": f"{local_ip()}:{port}",
            "public": public, "ago": ago}


def status() -> dict:
    room = lan_room()
    public = (room or {}).get("public") or ""
    return {"ip": local_ip(), "room": room, "public": public,
            "version": (instances.current() or {}).get("version") or cfg.get("last_version") or ""}


TIPS = [
    ("同一个 Wi-Fi 下", "朋友在「多人游戏 → 直接连接」里输入上面的地址即可进服。"),
    ("跨网络", "需要内网穿透：把本机 TCP 端口映射出去，或用 ZeroTier / Tailscale 组一个虚拟局域网。"),
    ("防火墙", "第一次开房时 Windows 可能弹窗，记得允许 Java 通过专用网络。"),
    ("正版验证", "服务端 online-mode=true 时，朋友必须用正版账号登录 JiaMCL。"),
]