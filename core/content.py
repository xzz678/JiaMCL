"""资源包 / 光影 / 数据包：安装、启用、删除与版本兼容判断。"""
import json
import shutil
import zipfile
from pathlib import Path

from .plat import open_path

from . import instances
from .config import cfg

KINDS = {
    "resourcepacks": "资源包",
    "shaderpacks": "光影",
    "datapacks": "数据包",
}

# 资源包 pack_format 与游戏版本的对照（大致区间，用于筛不兼容项）
PACK_FORMATS = [
    ((1, 6, 1), (1, 8, 9), 1), ((1, 9, 0), (1, 10, 2), 2), ((1, 11, 0), (1, 12, 2), 3),
    ((1, 13, 0), (1, 14, 4), 4), ((1, 15, 0), (1, 16, 1), 5), ((1, 16, 2), (1, 16, 5), 6),
    ((1, 17, 0), (1, 17, 1), 7), ((1, 18, 0), (1, 18, 2), 8), ((1, 19, 0), (1, 19, 2), 9),
    ((1, 19, 3), (1, 19, 3), 12), ((1, 19, 4), (1, 20, 1), 15), ((1, 20, 2), (1, 20, 4), 18),
    ((1, 20, 5), (1, 21, 0), 22), ((1, 21, 1), (1, 21, 3), 34), ((1, 21, 4), (1, 99, 99), 46),
]


def game_dir() -> Path:
    inst = instances.current()
    if inst:
        p = instances.instance_dir(inst)
        if p:
            return p
    return Path(cfg.game_dir)


def dir_for(kind: str) -> Path:
    d = game_dir() / kind
    d.mkdir(parents=True, exist_ok=True)
    return d


def _version_tuple(version: str):
    parts = []
    for chunk in (version or "").replace("-", ".").split("."):
        if chunk.isdigit():
            parts.append(int(chunk))
        else:
            break
    return tuple(parts) if parts else (0,)


def expected_format(mc_version: str) -> int:
    v = _version_tuple(mc_version)
    for low, high, fmt in PACK_FORMATS:
        if low <= v <= high:
            return fmt
    return 0


def pack_format_of(path: Path):
    try:
        if path.suffix.lower() != ".zip":
            meta = path / "pack.mcmeta"
            if meta.exists():
                data = json.loads(meta.read_text("utf-8", "replace"))
                return int((data.get("pack") or {}).get("pack_format") or 0)
            return 0
        with zipfile.ZipFile(path) as zf:
            name = next((n for n in zf.namelist() if n.lower().endswith("pack.mcmeta")), "")
            if not name:
                return 0
            data = json.loads(zf.read(name).decode("utf-8", "replace"))
            return int((data.get("pack") or {}).get("pack_format") or 0)
    except Exception:
        return 0


def list_items(kind: str) -> list:
    d = dir_for(kind)
    mc_version = (instances.current() or {}).get("version") or cfg.get("last_version") or ""
    want = expected_format(mc_version) if kind == "resourcepacks" else 0
    out = []
    for p in sorted(d.iterdir(), key=lambda x: x.name.lower()):
        if p.is_dir():
            enabled = True
        elif p.suffix.lower() in (".zip", ".disabled"):
            enabled = not p.name.lower().endswith(".disabled")
        else:
            continue
        fmt = pack_format_of(p if enabled else p) if kind == "resourcepacks" else 0
        if kind == "resourcepacks" and not enabled:
            fmt = 0
        compatible = True
        if kind == "resourcepacks" and want and fmt:
            compatible = abs(fmt - want) <= 2
        out.append({
            "name": p.name.replace(".disabled", ""),
            "path": str(p),
            "enabled": enabled,
            "size": p.stat().st_size if p.is_file() else 0,
            "format": fmt,
            "compatible": compatible,
        })
    return out


def install(kind: str, src_path: str) -> str:
    src = Path(src_path)
    if not src.exists():
        raise RuntimeError("文件不存在")
    d = dir_for(kind)
    if src.suffix.lower() == ".zip" or src.is_dir():
        name = src.name
    else:
        name = src.name + ".zip"
    dest = d / name
    if dest.resolve() == src.resolve():
        return str(dest)
    if src.is_dir():
        shutil.copytree(src, dest, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dest)
    return str(dest)


def set_enabled(kind: str, path: str, enabled: bool) -> str:
    p = Path(path)
    name = p.name
    if enabled and name.lower().endswith(".disabled"):
        target = p.with_name(name[:-9])
    elif not enabled and not name.lower().endswith(".disabled"):
        target = p.with_name(name + ".disabled")
    else:
        return str(p)
    try:
        p.rename(target)
        return str(target)
    except Exception as e:
        raise RuntimeError(f"重命名失败：{e}")


def remove(kind: str, path: str) -> None:
    p = Path(path)
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p.exists():
        p.unlink()


def shader_support() -> dict:
    """检查当前实例是否装了 Iris / OptiFine。"""
    mods = game_dir() / "mods"
    iris = optifine = False
    if mods.exists():
        for p in mods.iterdir():
            n = p.name.lower()
            if n.startswith("iris") and n.endswith(".jar"):
                iris = True
            if "optifine" in n and n.endswith(".jar"):
                optifine = True
    version = ((instances.current() or {}).get("version") or "").lower()
    if "optifine" in version:
        optifine = True
    return {"iris": iris, "optifine": optifine, "ok": iris or optifine}


def open_folder(kind: str) -> str:
    import os
    d = dir_for(kind)
    try:
        open_path(d)
    except Exception:
        pass
    return str(d)