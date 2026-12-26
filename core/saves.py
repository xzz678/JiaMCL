"""游戏存档读取与管理（PCL-Living-Fork 存档页的 Python 版）。

只读解析 `level.dat` 的 NBT，拿到世界名、版本、模式、种子、出生点、游玩时间；
`icon.png` 作为存档预览图。删除 / 备份都限制在当前实例的 saves 目录内。
"""
import gzip
import os
import shutil
import struct
import time
import zipfile
from datetime import datetime
from pathlib import Path

from .config import DATA_DIR

_TAG_END = 0
_TAG_BYTE = 1
_TAG_SHORT = 2
_TAG_INT = 3
_TAG_LONG = 4
_TAG_FLOAT = 5
_TAG_DOUBLE = 6
_TAG_BYTE_ARRAY = 7
_TAG_STRING = 8
_TAG_LIST = 9
_TAG_COMPOUND = 10
_TAG_INT_ARRAY = 11
_TAG_LONG_ARRAY = 12

_FORMATS = {
    _TAG_BYTE: ">b", _TAG_SHORT: ">h", _TAG_INT: ">i",
    _TAG_LONG: ">q", _TAG_FLOAT: ">f", _TAG_DOUBLE: ">d",
}
_CACHE = {}


def _read_string(f):
    raw = f.read(2)
    if len(raw) != 2:
        raise ValueError("NBT 字符串长度缺失")
    length = struct.unpack(">H", raw)[0]
    data = f.read(length)
    if len(data) != length:
        raise ValueError("NBT 字符串不完整")
    return data.decode("utf-8", "replace")


def _read_payload(f, tag, depth=0):
    if depth > 96:
        raise ValueError("NBT 嵌套过深")
    if tag in _FORMATS:
        raw = f.read(struct.calcsize(_FORMATS[tag]))
        if len(raw) != struct.calcsize(_FORMATS[tag]):
            raise ValueError("NBT 数值不完整")
        return struct.unpack(_FORMATS[tag], raw)[0]
    if tag == _TAG_BYTE_ARRAY:
        n = struct.unpack(">i", f.read(4))[0]
        if n < 0 or n > 256 * 1024 * 1024:
            raise ValueError("NBT 字节数组过大")
        return f.read(n)
    if tag == _TAG_STRING:
        return _read_string(f)
    if tag == _TAG_LIST:
        elem = f.read(1)[0]
        n = struct.unpack(">i", f.read(4))[0]
        if n < 0 or n > 50_000_000:
            raise ValueError("NBT 列表过大")
        return [_read_payload(f, elem, depth + 1) for _ in range(n)]
    if tag == _TAG_COMPOUND:
        out = {}
        while True:
            t = f.read(1)
            if not t:
                raise ValueError("NBT 复合标签意外结束")
            t = t[0]
            if t == _TAG_END:
                return out
            name = _read_string(f)
            out[name] = _read_payload(f, t, depth + 1)
    if tag == _TAG_INT_ARRAY:
        n = struct.unpack(">i", f.read(4))[0]
        if n < 0 or n > 50_000_000:
            raise ValueError("NBT 整数数组过大")
        raw = f.read(n * 4)
        return list(struct.unpack(">" + "i" * n, raw))
    if tag == _TAG_LONG_ARRAY:
        n = struct.unpack(">i", f.read(4))[0]
        if n < 0 or n > 50_000_000:
            raise ValueError("NBT 长整数数组过大")
        raw = f.read(n * 8)
        return list(struct.unpack(">" + "q" * n, raw))
    raise ValueError(f"未知 NBT 标签：{tag}")


def read_nbt(path) -> dict:
    """读取 gzip 压缩的 NBT 文件，返回最外层 compound。"""
    with gzip.open(str(path), "rb") as f:
        tag = f.read(1)
        if not tag:
            return {}
        if tag[0] != _TAG_COMPOUND:
            raise ValueError("NBT 根不是 compound")
        _read_string(f)       # 根名字（通常为空）
        value = _read_payload(f, _TAG_COMPOUND)
    return value if isinstance(value, dict) else {}


def saves_dir(inst) -> Path:
    from . import instances
    return instances.instance_dir(inst or {}) / "saves"


def _mode_text(mode, hardcore=False):
    if hardcore:
        return "极限模式"
    return {0: "生存模式", 1: "创造模式", 2: "冒险模式", 3: "旁观模式"}.get(
        mode if isinstance(mode, int) else -1, "未知模式")


def _difficulty_text(value):
    return {0: "和平", 1: "简单", 2: "普通", 3: "困难"}.get(
        value if isinstance(value, int) else -1, "未知")


def format_played(ms):
    try:
        ms = int(ms or 0)
    except Exception:
        ms = 0
    if ms <= 0:
        return "未知"
    try:
        dt = datetime.fromtimestamp(ms / 1000.0)
    except Exception:
        return "未知"
    now = datetime.now()
    if dt.date() == now.date():
        return "今天 " + dt.strftime("%H:%M")
    if (now.date() - dt.date()).days == 1:
        return "昨天 " + dt.strftime("%H:%M")
    if dt.year == now.year:
        return f"{dt.month}月{dt.day}日"
    return f"{dt.year}年{dt.month}月{dt.day}日"


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for root, _dirs, files in os.walk(path):
            for name in files:
                try:
                    total += os.path.getsize(os.path.join(root, name))
                except OSError:
                    pass
    except OSError:
        pass
    return total


def read_save(inst, folder, with_size=False) -> dict:
    """读一个存档目录的元数据。`folder` 可以是名称或完整路径。"""
    sd = saves_dir(inst).resolve()
    p = Path(folder)
    if not p.is_absolute():
        p = sd / str(folder)
    try:
        p = p.resolve()
        p.relative_to(sd)
    except Exception:
        return {}
    level = p / "level.dat"
    if not level.is_file():
        return {}
    try:
        st_level = level.stat()
        st_icon = (p / "icon.png").stat() if (p / "icon.png").is_file() else None
        cache_key = str(p)
        mtime = (st_level.st_mtime_ns, st_icon.st_mtime_ns if st_icon else 0)
        cached = _CACHE.get(cache_key)
        if cached and cached[0] == mtime:
            base = dict(cached[1])
        else:
            root = read_nbt(level)
            data = root.get("Data") if isinstance(root.get("Data"), dict) else root
            ver = data.get("Version") if isinstance(data.get("Version"), dict) else {}
            ds = data.get("difficulty_settings")
            if not isinstance(ds, dict):
                ds = {}
            hardcore = bool(data.get("hardcore") or data.get("hardCore")
                            or ds.get("hardcore"))
            last = int(data.get("LastPlayed") or 0)
            if last <= 0:
                last = int(st_level.st_mtime * 1000)
            spawn = None
            if all(k in data for k in ("SpawnX", "SpawnY", "SpawnZ")):
                spawn = (data.get("SpawnX"), data.get("SpawnY"), data.get("SpawnZ"))
            elif isinstance(data.get("spawn"), dict):
                pos = data.get("spawn", {}).get("pos")
                if isinstance(pos, list) and len(pos) >= 3:
                    spawn = tuple(int(v) for v in pos[:3])
            if spawn is None:
                player = data.get("Player") if isinstance(data.get("Player"), dict) else {}
                pos = player.get("Pos")
                if isinstance(pos, list) and len(pos) >= 3:
                    spawn = tuple(int(v) for v in pos[:3])
            raw_difficulty = ds.get("difficulty", data.get("Difficulty"))
            if isinstance(raw_difficulty, str):
                difficulty_text = {"peaceful": "和平", "easy": "简单",
                                   "normal": "普通", "hard": "困难"}.get(
                                       raw_difficulty.lower(), raw_difficulty)
                difficulty_value = raw_difficulty
            else:
                difficulty_value = raw_difficulty
                difficulty_text = _difficulty_text(raw_difficulty)
            # 1.21.9+ / 26.x 把种子移到 world_gen_settings.dat（NBT 根下 data.seed）
            seed = data.get("RandomSeed")
            if seed is None:
                for wg_rel in ("data/minecraft/world_gen_settings.dat",
                               "dimensions/minecraft/overworld/data/world_gen_settings.dat"):
                    wf = p / wg_rel
                    if wf.is_file():
                        try:
                            wg = read_nbt(wf)
                            wd = wg.get("data") if isinstance(wg.get("data"), dict) else wg
                            if isinstance(wd, dict) and wd.get("seed") is not None:
                                seed = wd.get("seed")
                                break
                        except Exception:
                            pass
            base = {
                "folder": p.name,
                "path": str(p),
                "name": str(data.get("LevelName") or p.name),
                "version": str(ver.get("Name") or data.get("version") or "未知版本"),
                "snapshot": bool(ver.get("Snapshot") or False),
                "data_version": data.get("DataVersion"),
                "mode": data.get("GameType") if isinstance(data.get("GameType"), int) else -1,
                "mode_text": _mode_text(data.get("GameType"),
                                        hardcore),
                "hardcore": hardcore,
                "difficulty": difficulty_value,
                "difficulty_text": difficulty_text,
                "allow_commands": bool(data.get("allowCommands")),
                "seed": seed,
                "spawn": spawn,
                "last_played": last,
                "last_played_text": format_played(last),
                "day_time": data.get("DayTime") or data.get("Time") or 0,
                "icon_path": str(p / "icon.png") if (p / "icon.png").is_file() else "",
                "icon_mtime": st_icon.st_mtime if st_icon else 0,
            }
            _CACHE[cache_key] = (mtime, dict(base))
        if with_size:
            try:
                sst = p.stat()
                skey = (sst.st_mtime_ns, base.get("_size_cache", (0,))[0])
                # 不递归缓存 mtime 的子文件，只在预览时计算一次（几十毫秒到几百毫秒）
                size = _dir_size(p)
                base["size"] = size
            except Exception:
                base["size"] = 0
        base.setdefault("size", 0)
        return base
    except Exception:
        return {}


def list_saves(inst) -> list:
    sd = saves_dir(inst)
    if not sd.is_dir():
        return []
    out = []
    try:
        entries = list(sd.iterdir())
    except OSError:
        return []
    for folder in entries:
        try:
            if not folder.is_dir() or not (folder / "level.dat").is_file():
                continue
        except OSError:
            continue
        info = read_save(inst, folder.name)
        if info:
            out.append(info)
    out.sort(key=lambda s: (s.get("last_played") or 0, s.get("name") or ""), reverse=True)
    return out


def recent_save(inst):
    items = list_saves(inst)
    return items[0] if items else None


def delete_save(inst, folder):
    sd = saves_dir(inst).resolve()
    p = (sd / str(folder)).resolve()
    try:
        p.relative_to(sd)
    except Exception:
        raise RuntimeError("存档路径不在当前实例的 saves 目录内")
    if p == sd or not p.is_dir():
        raise RuntimeError("存档不存在")
    # 防止误删仍在运行中的游戏正在使用的世界：由 UI 调用前检查
    shutil.rmtree(p)
    _CACHE.pop(str(p), None)


def backup_save(inst, folder, dest_dir=None) -> str:
    """把存档目录打成 zip，返回备份文件路径。"""
    sd = saves_dir(inst).resolve()
    p = (sd / str(folder)).resolve()
    try:
        p.relative_to(sd)
    except Exception:
        raise RuntimeError("存档路径不在当前实例的 saves 目录内")
    if not p.is_dir():
        raise RuntimeError("存档不存在")
    out_dir = Path(dest_dir) if dest_dir else Path(DATA_DIR) / "save_backups"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch if ch not in '<>:"/\\|?*' else "_" for ch in p.name).strip() or "world"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = out_dir / f"{safe}_{stamp}.zip"
    n = 2
    while target.exists():
        target = out_dir / f"{safe}_{stamp}_{n}.zip"
        n += 1
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, _dirs, files in os.walk(p):
            for name in files:
                fp = Path(root) / name
                if fp.is_symlink():
                    continue
                arc = Path(p.name) / fp.relative_to(p)
                try:
                    zf.write(fp, arc.as_posix())
                except OSError:
                    pass
    return str(target)


def is_game_running():
    try:
        from . import launch
        return launch.current_proc() is not None
    except Exception:
        return False
