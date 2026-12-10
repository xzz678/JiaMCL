"""游戏目录管理：识别并添加已有的 .minecraft 文件夹（类似 PCL 的「添加现有文件夹」）。"""
import json
import re
from pathlib import Path

from .config import cfg


def scan_versions(path) -> list:
    """扫描 <dir>/versions/*/​*.json，返回 [{id, loader, path}]。"""
    base = Path(path) / "versions"
    out = []
    if not base.exists():
        return out
    for d in sorted(base.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        jsons = list(d.glob("*.json"))
        if not jsons:
            continue
        loader = "原版"
        low = d.name.lower()
        if "fabric" in low:
            loader = "Fabric"
        elif "quilt" in low:
            loader = "Quilt"
        elif "neoforge" in low:
            loader = "NeoForge"
        elif "forge" in low:
            loader = "Forge"
        elif "optifine" in low:
            loader = "OptiFine"
        out.append({"id": d.name, "loader": loader, "path": str(d)})
    return out


def detect(path) -> dict:
    """判断一个文件夹是不是可用的游戏目录。"""
    p = Path(path)
    info = {"path": str(p), "ok": False, "reason": "", "versions": [],
            "has_mods": False, "has_saves": False, "kind": ""}
    if not p.exists() or not p.is_dir():
        info["reason"] = "路径不存在"
        return info

    # 用户可能选到的是 versions/<版本名>，自动往上找一层
    if p.name != "versions" and (p / "versions").exists() is False and p.parent.name == "versions":
        p = p.parent.parent
        info["path"] = str(p)

    versions = scan_versions(p)
    looks_mc = (p / "versions").exists() or (p / "launcher_profiles.json").exists() \
        or (p / "launcher_accounts.json").exists() or (p / "mods").exists() \
        or (p / "saves").exists() or (p / "options.txt").exists()
    if not looks_mc:
        info["reason"] = "这个文件夹里没有 versions / mods / saves，看起来不是 Minecraft 目录"
        return info
    info["ok"] = True
    info["versions"] = versions
    info["has_mods"] = (p / "mods").exists()
    info["has_saves"] = (p / "saves").exists()
    info["kind"] = "整合包目录" if (p / "mods").exists() and versions else "游戏目录"
    if not versions:
        info["reason"] = "目录可用，但没有扫描到已安装版本"
    return info


def recent_dirs() -> list:
    items = cfg.get("recent_dirs") or []
    return [i for i in items if Path(i.get("path", "")).exists()]


def remember(path) -> list:
    p = str(Path(path))
    items = [i for i in (cfg.get("recent_dirs") or []) if i.get("path") != p]
    items.insert(0, {"path": p, "name": Path(p).name or p})
    cfg["recent_dirs"] = items[:8]
    cfg.save()
    return cfg["recent_dirs"]


def switch_to(path):
    """把当前游戏目录切到指定文件夹。"""
    p = str(Path(path))
    cfg["game_dir"] = p
    cfg.save()
    remember(p)
    return p