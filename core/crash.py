"""崩溃/异常日志分析：把常见 Java 报错翻译成中文建议。"""
import os
import re
import time
from pathlib import Path

from .plat import open_path

from .config import cfg

RULES = [
    (r"java\.lang\.OutOfMemoryError", "内存不够",
     "把「内存分配」调大（建议 4–8 GB），或关掉占用内存的模组。"),
    (r"UnsupportedClassVersionError|class file version (\d+)",
     "Java 版本太低/太高", "这个版本需要更高或更低的 Java，去「Java」页下载匹配的运行时。"),
    (r"NoClassDefFoundError.*(?:net/minecraft|com/mojang)", "缺少核心库",
     "客户端文件不完整，重新下载该版本或校验 libraries。"),
    (r"java\.lang\.NoSuchMethodError", "模组之间版本冲突",
     "通常是多个模组依赖不同版本的同一个库，逐个禁用可疑模组排查。"),
    (r"ModResolutionException|Incompatible mod set|Mod file .* is not compatible",
     "模组不兼容", "模组与当前游戏版本或加载器版本不匹配，去模组页按版本筛选后重装。"),
    (r"Mixin.*(?:apply|inject).*failed|InvalidInjectionException", "Mixin 注入失败",
     "模组与当前版本不兼容，先只留一个模组启动看看，再逐个加回来。"),
    (r"Could not find or load main class|Error: Could not find or load", "启动类找不到",
     "安装目录被破坏，重新安装该版本。"),
    (r"GLFW error|Failed to create window|Pixel format not accelerated", "显卡/驱动问题",
     "更新显卡驱动，或在设置里关掉光影/降低画质。"),
    (r"java\.lang\.StackOverflowError", "递归溢出",
     "多为模组死循环，禁用最近安装的模组。"),
    (r"Pixel format not accelerated|WGL", "OpenGL 不可用",
     "安装显卡驱动，笔记本请确认用独立显卡运行 Java。"),
    (r"Failed to download|Connection reset|java\.net\.UnknownHostException", "网络问题",
     "改用镜像源，或检查代理/VPN 设置。"),
    (r"DLL load failed|The specified module could not be found", "缺少系统运行库",
     "安装 Microsoft Visual C++ 运行库后重试。"),
]


def analyze(text: str) -> list:
    """返回 [(标题, 建议)]，最多 4 条。"""
    hits, seen = [], set()
    for pattern, title, advice in RULES:
        if title in seen:
            continue
        m = re.search(pattern, text or "", re.IGNORECASE)
        if m:
            seen.add(title)
            extra = ""
            if "class file version" in pattern:
                extra = f"（日志里是 {m.group(1)}）" if m.groups() else ""
            hits.append((title + extra, advice))
        if len(hits) >= 4:
            break
    return hits


def crash_dir(game_dir=None) -> Path:
    base = Path(game_dir or cfg.game_dir)
    return base / "crash-reports"


def latest_crash(game_dir=None, within_minutes: int = 30):
    """返回最近一份崩溃报告 (path, text)，没有则 (None, "")。"""
    d = crash_dir(game_dir)
    if not d.exists():
        return None, ""
    files = sorted(d.glob("crash-*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None, ""
    latest = files[0]
    if within_minutes and time.time() - latest.stat().st_mtime > within_minutes * 60:
        pass
    try:
        return latest, latest.read_text("utf-8", "replace")
    except Exception:
        return latest, ""


def latest_log(game_dir=None, lines: int = 200) -> str:
    p = Path(game_dir or cfg.game_dir) / "logs" / "latest.log"
    if not p.exists():
        return ""
    try:
        return "\n".join(p.read_text("utf-8", "replace").splitlines()[-lines:])
    except Exception:
        return ""


def summarize(game_dir=None) -> dict:
    """启动失败后的汇总：报告路径 + 命中条目 + 日志尾部。"""
    path, text = latest_crash(game_dir)
    if not text:
        text = latest_log(game_dir)
    items = analyze(text)
    if not items and text:
        items = [("没有识别出已知错误", "把 logs/latest.log 最后 50 行发出来，或检查 Java 版本与模组。")]
    return {"path": str(path) if path else "", "items": items,
            "text": text[-8000:] if text else ""}


def open_folder(game_dir=None) -> str:
    d = crash_dir(game_dir)
    d.mkdir(parents=True, exist_ok=True)
    try:
        open_path(d)
    except Exception:
        pass
    return str(d)