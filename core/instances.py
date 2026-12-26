"""实例 = 版本：当前游戏目录 ``versions`` 下的一个已安装版本（PCL 风格）。

PCL 把每个 ``versions/<版本名>`` 当作一个实例：概览 / 设置 / Mod 管理 / 导出
都围绕这个版本文件夹展开。本模块提供这一模型的数据层，同时保留
``inst["version"]``、``instance_dir(inst)`` 等字段/接口，启动器其余模块
无需关心实例是目录还是版本。

版本独立设置存放在 ``versions/<版本名>/JiaMCL/instance.json``。默认
「版本隔离」模式为 ``auto``：版本文件夹里已有 mods / saves / options.txt
等独立内容时，启动器把该版本文件夹当作游戏目录；否则使用当前游戏目录。
"""
import json
import os
import re
import shutil
import time
import uuid
import zipfile
from pathlib import Path

from .config import cfg

META_DIR = "JiaMCL"
META_FILE = "instance.json"
LOGO_FILE = "logo.png"
SUBDIRS = ("mods", "resourcepacks", "shaderpacks", "saves", "config",
           "datapacks", "crash-reports", "logs", "screenshots")

LOADER_NAMES = {
    "fabric": "Fabric",
    "quilt": "Quilt",
    "forge": "Forge",
    "neoforge": "NeoForge",
    "optifine": "OptiFine",
}
LOADER_DEPS = {
    "fabric": "fabric-loader",
    "quilt": "quilt-loader",
    "forge": "forge",
    "neoforge": "neoforge",
}
META_DEFAULTS = {
    "note": "",
    "hidden": False,
    "favorite": False,
    "mc_version": "",
    "isolation": "auto",
    "java": "",
    "memory_mb": 0,
    "jvm_args": "",
    "game_args": "",
    "server": "",
    "memory_optimize": None,
}
_BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_VERSION_EXACT = re.compile(
    r"^\d+\.\d+(?:\.\d+)?(?:-(?:pre|rc|snapshot)\d*)?$")
_SNAPSHOT = re.compile(r"^\d{2}w\d{2}[a-z]$", re.I)
_VERSION_SEARCH = re.compile(r"\d+\.\d+(?:\.\d+)?(?:-(?:pre|rc)\d+)?")
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
             *(f"lpt{i}" for i in range(1, 10))}


# ------------------------------------------------------------------ 路径
def version_root() -> Path:
    return Path(cfg.game_dir) / "versions"


def root_dir() -> Path:
    """整合包 / 隔离目录的存放根目录（仍放在当前游戏目录下）。"""
    return Path(cfg.game_dir) / "instances"


def _version_dir(iid) -> Path:
    return version_root() / str(iid)


def _json_path(vdir: Path, iid: str):
    f = vdir / f"{iid}.json"
    if f.exists():
        return f
    files = sorted(vdir.glob("*.json"))
    return files[0] if files else None


def _read_json(path):
    try:
        data = json.loads(Path(path).read_text("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _meta_path(vdir: Path) -> Path:
    return vdir / META_DIR / META_FILE


def _id_of(inst) -> str:
    if isinstance(inst, dict):
        return str(inst.get("id") or "")
    return str(inst or "")


def _read_meta_dir(vdir: Path) -> dict:
    meta = dict(META_DEFAULTS)
    raw = _read_json(_meta_path(vdir))
    if not isinstance(raw, dict):
        return meta
    # 兼容旧键名
    if "version" in raw and not raw.get("mc_version"):
        raw["mc_version"] = raw.get("version")
    if "description" in raw and not raw.get("note"):
        raw["note"] = raw.get("description")
    for k in META_DEFAULTS:
        if k in raw:
            meta[k] = raw[k]
    return _normalize_meta(meta)


def _normalize_meta(meta: dict) -> dict:
    out = dict(META_DEFAULTS)
    out.update(meta or {})
    out["note"] = str(out.get("note") or "")
    out["hidden"] = bool(out.get("hidden"))
    out["favorite"] = bool(out.get("favorite"))
    out["mc_version"] = str(out.get("mc_version") or "").strip()
    mode = str(out.get("isolation") or "auto").lower()
    if mode in ("true", "on", "1", "yes", "开启"):
        mode = "on"
    elif mode in ("false", "off", "0", "no", "关闭"):
        mode = "off"
    out["isolation"] = mode if mode in ("auto", "on", "off") else "auto"
    out["java"] = str(out.get("java") or "").strip()
    try:
        out["memory_mb"] = max(0, int(out.get("memory_mb") or 0))
    except Exception:
        out["memory_mb"] = 0
    out["jvm_args"] = str(out.get("jvm_args") or "")
    out["game_args"] = str(out.get("game_args") or "")
    out["server"] = str(out.get("server") or "").strip()
    mo = out.get("memory_optimize")
    out["memory_optimize"] = None if mo is None else bool(mo)
    return out


def _write_meta_dir(vdir: Path, meta: dict) -> None:
    try:
        path = _meta_path(vdir)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_normalize_meta(meta), ensure_ascii=False,
                                   indent=2), "utf-8")
    except Exception:
        pass


def read_meta(iid) -> dict:
    vdir = _version_dir(_id_of(iid))
    if not vdir.is_dir():
        return dict(META_DEFAULTS)
    return _read_meta_dir(vdir)


def write_meta(iid, meta: dict) -> None:
    vdir = _version_dir(_id_of(iid))
    if vdir.is_dir():
        _write_meta_dir(vdir, meta)


# ------------------------------------------------------------------ 版本信息
def _detect_mc_version(vdir: Path, data: dict, meta: dict) -> str:
    saved = str(meta.get("mc_version") or "").strip()
    if saved:
        return saved
    cands = []

    def add(v):
        v = str(v or "").strip()
        if v and v not in cands:
            cands.append(v)

    add(data.get("clientVersion"))
    # 顺着 inheritsFrom 找到最底层的版本 id（Forge/Fabric 版本真正的 MC 版本）
    cur = data
    base_id = ""
    seen = set()
    for _ in range(8):
        if not isinstance(cur, dict) or not cur.get("inheritsFrom"):
            break
        pid = str(cur.get("inheritsFrom") or "")
        if not pid or pid in seen:
            break
        seen.add(pid)
        base_id = pid
        pj = _read_json(_json_path(version_root() / pid, pid))
        if not pj:
            break
        cur = pj
    add(base_id)
    add(data.get("jar"))
    add(data.get("id"))
    add(vdir.name)
    first_search = ""
    for c in cands:
        if _SNAPSHOT.match(c):
            return c
        if _VERSION_EXACT.match(c):
            return c
        if not first_search:
            m = _VERSION_SEARCH.search(c)
            if m:
                first_search = m.group(0)
    if first_search:
        return first_search
    return base_id or cands[-1] if cands else ""


def _loader_version(libs: list, markers: tuple, mc_version: str) -> str:
    for item in libs:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        low = name.lower()
        if any(m in low for m in markers):
            parts = name.split(":")
            if len(parts) >= 3:
                ver = parts[2]
                if mc_version and ver.startswith(mc_version + "-"):
                    ver = ver[len(mc_version) + 1:]
                return ver
    return ""


def _detect_loader(data: dict, vdir: Path, mc_version: str = "") -> tuple:
    libs = [x for x in (data.get("libraries") or []) if isinstance(x, dict)]
    names = [str(x.get("name") or "") for x in libs]
    lib_text = " ".join(names).lower()
    folder = vdir.name.lower()
    # 先看 libraries；PCL 常见版本即使改了显示名也能认出来
    if "net.fabricmc:fabric-loader" in lib_text:
        return "fabric", _loader_version(libs, ("fabric-loader",), mc_version)
    if "org.quiltmc:quilt-loader" in lib_text:
        return "quilt", _loader_version(libs, ("quilt-loader",), mc_version)
    if ("net.neoforged:neoforge" in lib_text
            or "net.neoforged:fmlloader" in lib_text
            or "net.neoforged.fancymodloader" in lib_text):
        return "neoforge", _loader_version(
            libs, ("neoforge", "fmlloader", "fancymodloader"), mc_version)
    if "net.minecraftforge:forge" in lib_text or "net.minecraftforge:fmlloader" in lib_text:
        return "forge", _loader_version(libs, ("minecraftforge:forge", "fmlloader"), mc_version)
    if "optifine" in lib_text:
        return "optifine", _loader_version(libs, ("optifine",), mc_version)
    # 旧版本 / 自定义版本可能没有 libraries，退回文件夹名
    if "neoforge" in folder:
        return "neoforge", _loader_version(libs, ("neoforge", "fmlloader"), mc_version)
    if "forge" in folder:
        return "forge", _loader_version(libs, ("forge",), mc_version)
    if "quilt" in folder:
        return "quilt", _loader_version(libs, ("quilt",), mc_version)
    if "fabric" in folder:
        return "fabric", _loader_version(libs, ("fabric",), mc_version)
    if "optifine" in folder:
        return "optifine", _loader_version(libs, ("optifine",), mc_version)
    return "", ""


def _kind_of(data: dict) -> str:
    t = str(data.get("type") or "release").lower()
    if t == "release":
        return "release"
    if "old" in t:
        return "old"
    if t.startswith("snapshot"):
        return "snapshot"
    return "release"


def _auto_indie(vdir: Path) -> bool:
    """与旧版启动流程一致：版本目录里已有独立内容就启用版本隔离。"""
    for name in ("mods", "saves", "options.txt", "config",
                 "resourcepacks", "shaderpacks"):
        if (vdir / name).exists():
            return True
    return False


def _is_indie(vdir: Path, mode: str) -> bool:
    mode = str(mode or "auto").lower()
    if mode == "on":
        return True
    if mode == "off":
        return False
    return _auto_indie(vdir)


def _build(vdir: Path):
    if not vdir.is_dir():
        return None
    iid = vdir.name
    jf = _json_path(vdir, iid)
    if not jf:
        return None
    data = _read_json(jf)
    meta = _read_meta_dir(vdir)
    mc_version = _detect_mc_version(vdir, data, meta)
    loader, loader_version = _detect_loader(data, vdir, mc_version)
    mode = meta["isolation"]
    indie = _is_indie(vdir, mode)
    root = vdir.parent.parent
    logo = vdir / META_DIR / LOGO_FILE
    icon = str(logo) if logo.exists() else ""
    try:
        mtime = jf.stat().st_mtime
    except Exception:
        mtime = 0.0
    return {
        "id": iid,
        "name": iid,
        "version": mc_version,
        "mc_version": mc_version,
        "loader": loader,
        "loader_label": LOADER_NAMES.get(loader, ""),
        "loader_version": loader_version,
        "type": data.get("type", "release"),
        "kind": _kind_of(data),
        "dir": str(vdir if indie else root),
        "path_version": str(vdir),
        "path_json": str(jf),
        "icon": icon,
        "note": meta["note"],
        "hidden": meta["hidden"],
        "favorite": meta["favorite"],
        "isolation": mode,
        "java": meta["java"],
        "memory_mb": meta["memory_mb"],
        "jvm_args": meta["jvm_args"],
        "game_args": meta["game_args"],
        "server": meta["server"],
        "memory_optimize": meta.get("memory_optimize"),
        "mtime": mtime,
    }


def _public_copy(inst: dict) -> dict:
    return dict(inst)


# ------------------------------------------------------------------ 查询与切换
def list_all(include_hidden: bool = True) -> list:
    root = version_root()
    if not root.exists():
        return []
    out = []
    for d in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir():
            continue
        inst = _build(d)
        if not inst:
            continue
        if not include_hidden and inst.get("hidden"):
            continue
        out.append(inst)
    out.sort(key=lambda x: x.get("mtime", 0), reverse=True)
    return out


def get(iid) -> dict:
    iid = _id_of(iid)
    if not iid or Path(iid).name != iid:
        return {}
    return _build(_version_dir(iid)) or {}


def current() -> dict:
    iid = str(cfg.get("last_version") or "")
    if iid:
        inst = get(iid)
        if inst:
            return inst
    items = list_all(include_hidden=True)
    return items[0] if items else {}


def set_current(iid) -> dict:
    iid = _id_of(iid)
    inst = get(iid)
    if not inst:
        return {}
    cfg["last_version"] = iid
    cfg.save()
    return inst


def select(iid) -> dict:
    return set_current(iid)


# ------------------------------------------------------------------ 设置
def update(iid, **kw) -> dict:
    """更新版本独立设置；兼容 version/description 等旧字段名。"""
    iid = _id_of(iid)
    vdir = _version_dir(iid)
    if not vdir.is_dir():
        return {}
    meta = _read_meta_dir(vdir)
    if "version" in kw and "mc_version" not in kw:
        kw["mc_version"] = kw.pop("version")
    if "description" in kw and "note" not in kw:
        kw["note"] = kw.pop("description")
    for k in META_DEFAULTS:
        if k in kw:
            meta[k] = kw[k]
    _write_meta_dir(vdir, meta)
    return get(iid)


def set_icon(iid, src: str = "") -> str:
    """设置/清除自定义版本图标；图标复制到版本目录的 JiaMCL/logo.png。"""
    iid = _id_of(iid)
    vdir = _version_dir(iid)
    if not vdir.is_dir():
        raise RuntimeError("实例不存在")
    dest = vdir / META_DIR / LOGO_FILE
    if not src:
        try:
            dest.unlink()
        except FileNotFoundError:
            pass
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"删除图标失败：{e}") from e
        return ""
    src_path = Path(src)
    if not src_path.is_file():
        raise RuntimeError("图片文件不存在")
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_path, dest)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"保存图标失败：{e}") from e
    return str(dest)


# ------------------------------------------------------------------ 重命名 / 删除
def _check_new_name(new_id: str) -> None:
    if not new_id:
        raise RuntimeError("版本名不能为空")
    if _BAD_NAME.search(new_id) or new_id in (".", ".."):
        raise RuntimeError('版本名不能包含 < > : " / \\ | ? * 这些字符')
    if new_id.endswith(".") or new_id.endswith(" "):
        raise RuntimeError("版本名不能以点或空格结尾")
    if new_id.lower() in _RESERVED:
        raise RuntimeError("这个名称是 Windows 保留名，请换一个")
    if len(new_id) > 120:
        raise RuntimeError("版本名太长")


def _safe_rename(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    if dst.exists():
        try:
            if os.path.samefile(src, dst):
                return
        except Exception:
            pass
        try:
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        except Exception:
            pass
    src.rename(dst)


def rename(iid, new_id: str) -> dict:
    """重命名版本：目录、版本 JSON、主 jar、natives 一起改，保持启动可用。"""
    old_id = _id_of(iid)
    new_id = str(new_id or "").strip()
    inst = get(old_id)
    if not inst:
        raise RuntimeError("实例不存在")
    if new_id == old_id:
        return inst
    _check_new_name(new_id)
    root = version_root()
    old_dir = root / old_id
    new_dir = root / new_id
    if new_dir.exists() and not (
            old_id.lower() == new_id.lower() and old_dir.exists()):
        raise RuntimeError(f'已存在名为「{new_id}」的版本')
    meta = _read_meta_dir(old_dir)
    if not meta.get("mc_version"):
        meta["mc_version"] = inst.get("version") or ""
    old_json = _json_path(old_dir, old_id)
    try:
        jf_data = _read_json(old_json) if old_json else {}
    except Exception:
        jf_data = {}
    only_case = old_id.lower() == new_id.lower()
    try:
        if only_case:
            tmp = root / (new_id + "_rename_tmp_" + uuid.uuid4().hex[:6])
            old_dir.rename(tmp)
            tmp.rename(new_dir)
        else:
            old_dir.rename(new_dir)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"重命名版本目录失败：{e}") from e

    # 版本 JSON：改文件名和内部 id
    try:
        cur_json = _json_path(new_dir, old_id) or _json_path(new_dir, new_id)
        target_json = new_dir / f"{new_id}.json"
        if cur_json is not None:
            jf_data = _read_json(cur_json) or jf_data
            if cur_json.name != target_json.name:
                # Windows 大小写不敏感：target_json.exists() 可能指向同一个文件，
                # 直接删除会把版本 JSON 删没，必须先改成临时名。
                tmp_json = new_dir / f".{new_id}.json.renaming"
                try:
                    tmp_json.unlink()
                except FileNotFoundError:
                    pass
                except Exception:
                    pass
                cur_json.rename(tmp_json)
                if target_json.exists():
                    try:
                        if not os.path.samefile(tmp_json, target_json):
                            target_json.unlink()
                    except Exception:
                        try:
                            target_json.unlink()
                        except Exception:
                            pass
                tmp_json.rename(target_json)
        jf_data["id"] = new_id
        target_json.write_text(json.dumps(jf_data, ensure_ascii=False, indent=2),
                               "utf-8")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"更新版本 JSON 失败：{e}") from e

    # 主 jar / natives 文件夹
    try:
        _safe_rename(new_dir / f"{old_id}.jar", new_dir / f"{new_id}.jar")
        _safe_rename(new_dir / f"{old_id}-natives",
                     new_dir / f"{new_id}-natives")
    except Exception:
        pass

    # 记录 MC 版本，避免改名后识别不到
    try:
        _write_meta_dir(new_dir, meta)
    except Exception:
        pass
    if str(cfg.get("last_version") or "") == old_id:
        cfg["last_version"] = new_id
        cfg.save()
    return get(new_id) or {}


def delete(iid, remove_files: bool = True) -> bool:
    """删除一个版本实例；若它是当前版本，自动切换到另一实例。"""
    iid = _id_of(iid)
    vdir = _version_dir(iid)
    if not vdir.is_dir():
        return False
    if remove_files:
        try:
            shutil.rmtree(vdir)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"删除版本失败：{e}") from e
    if str(cfg.get("last_version") or "") == iid:
        remaining = list_all(include_hidden=False) or list_all(include_hidden=True)
        cfg["last_version"] = remaining[0]["id"] if remaining else ""
        cfg.save()
    return True


def ensure_layout(path) -> None:
    p = Path(path)
    for sub in SUBDIRS:
        try:
            (p / sub).mkdir(parents=True, exist_ok=True)
        except Exception:
            pass


# ------------------------------------------------------------------ 目录 / 启动辅助
def version_dir(inst) -> Path:
    if isinstance(inst, dict) and inst.get("path_version"):
        return Path(inst["path_version"])
    return _version_dir(_id_of(inst))


def instance_dir(inst) -> Path:
    """该实例实际使用的游戏目录（版本隔离开=版本文件夹，关=游戏根目录）。"""
    vdir = version_dir(inst)
    mode = ""
    if isinstance(inst, dict):
        mode = str(inst.get("isolation") or "")
    if not mode:
        mode = _read_meta_dir(vdir).get("isolation", "auto")
    if _is_indie(vdir, mode):
        return vdir
    root = vdir.parent.parent
    return root if str(root) else Path(cfg.game_dir)


def dir_for(inst, kind: str) -> Path:
    d = instance_dir(inst) / kind
    d.mkdir(parents=True, exist_ok=True)
    return d


def mods_dir(inst) -> Path:
    return dir_for(inst, "mods")


def effective_memory(inst) -> int:
    if isinstance(inst, dict):
        try:
            m = int(inst.get("memory_mb") or 0)
        except Exception:
            m = 0
        if m > 0:
            return m
    try:
        return int(cfg.get("memory_mb") or 4096)
    except Exception:
        return 4096


def effective_java(inst) -> str:
    if isinstance(inst, dict):
        p = str(inst.get("java") or "").strip()
        if p:
            return p
    return str(cfg.get("java_path") or "")


# ------------------------------------------------------------------ Mod 文件
def _read_text_from_mod(path: Path, candidates: tuple) -> dict:
    """从 jar / 文件夹里读取 Mod 元数据；读不到返回空 dict。"""
    def decode(data):
        try:
            return data.decode("utf-8", "replace")
        except Exception:
            return ""

    files = {}
    try:
        if path.is_dir():
            for c in candidates:
                p = path / c
                if p.is_file():
                    files[c] = p.read_text("utf-8", "replace")
        else:
            with zipfile.ZipFile(path) as zf:
                names = set(zf.namelist())
                lower = {n.lower(): n for n in names}
                for c in candidates:
                    real = c if c in names else lower.get(c.lower())
                    if real:
                        files[c] = decode(zf.read(real))
    except Exception:
        return {}
    return files


def _toml_value(text: str, key: str) -> str:
    m = re.search(r'(?m)^\s*%s\s*=\s*"((?:[^"\\]|\\.)*)"' % re.escape(key), text)
    if m:
        return m.group(1).replace('\\"', '"')
    m = re.search(r"(?m)^\s*%s\s*=\s*'([^']*)'" % re.escape(key), text)
    return m.group(1) if m else ""


def _mod_meta_from_files(files: dict, fallback: str) -> dict:
    out = {"id": "", "name": "", "version": "", "authors": "", "desc": ""}
    try:
        if "fabric.mod.json" in files:
            d = json.loads(files["fabric.mod.json"])
            authors = d.get("authors") or []
            if isinstance(authors, list):
                authors = ", ".join(str(a.get("name") if isinstance(a, dict)
                                          else a) for a in authors)
            out.update(id=d.get("id") or "", name=d.get("name") or "",
                       version=d.get("version") or "", authors=authors or "",
                       desc=d.get("description") or "")
        elif "quilt.mod.json" in files:
            d = json.loads(files["quilt.mod.json"])
            q = d.get("quilt_loader") or {}
            md = q.get("metadata") or {}
            authors = md.get("contributors") or {}
            if isinstance(authors, dict):
                authors = ", ".join(str(k) for k in authors.keys())
            out.update(id=q.get("id") or "", name=md.get("name") or "",
                       version=q.get("version") or "", authors=authors or "",
                       desc=md.get("description") or "")
        elif "META-INF/mods.toml" in files or "META-INF/neoforge.mods.toml" in files:
            text = files.get("META-INF/neoforge.mods.toml") or \
                files.get("META-INF/mods.toml") or ""
            out.update(id=_toml_value(text, "modId"),
                       name=_toml_value(text, "displayName"),
                       version=_toml_value(text, "version"),
                       authors=_toml_value(text, "authors"),
                       desc=_toml_value(text, "description"))
        elif "mcmod.info" in files:
            raw = json.loads(files["mcmod.info"])
            items = raw.get("modList") if isinstance(raw, dict) else raw
            if isinstance(items, list) and items:
                d = items[0] or {}
                authors = d.get("authorList") or d.get("authors") or ""
                if isinstance(authors, list):
                    authors = ", ".join(str(a) for a in authors)
                out.update(id=d.get("modid") or "", name=d.get("name") or "",
                           version=d.get("version") or "",
                           authors=authors or "",
                           desc=d.get("description") or "")
    except Exception:
        pass
    if not out["name"]:
        out["name"] = fallback
    return out


# 实例内禁用的 Mod 使用 .jiamcl 后缀（例如 demo.jar -> demo.jar.jiamcl）；
# 旧的 .disabled / .old 仍识别为已禁用，启用时会自动还原文件名。
MOD_DISABLED_SUFFIX = ".jiamcl"
MOD_DISABLED_SUFFIXES = (".disabled", ".old", MOD_DISABLED_SUFFIX)


def _split_mod_disabled_suffix(name: str):
    low = name.lower()
    for suffix in MOD_DISABLED_SUFFIXES:
        if low.endswith(suffix):
            return name[:-len(suffix)], suffix
    return name, ""


def mod_file_is_disabled(name: str) -> bool:
    return bool(_split_mod_disabled_suffix(name)[1])


def _mod_meta(path: Path) -> dict:
    files = _read_text_from_mod(
        path,
        ("fabric.mod.json", "quilt.mod.json", "META-INF/mods.toml",
         "META-INF/neoforge.mods.toml", "mcmod.info"))
    fallback, _suffix = _split_mod_disabled_suffix(path.name)
    if fallback.lower().endswith((".jar", ".litemod")):
        fallback = fallback.rsplit(".", 1)[0]
    return _mod_meta_from_files(files, fallback)


def _is_mod_path(p: Path) -> bool:
    base, _suffix = _split_mod_disabled_suffix(p.name)
    base = base.lower()
    if base.endswith((".jar", ".litemod")):
        return True
    if p.is_dir():
        return (_read_text_from_mod(p, ("fabric.mod.json", "quilt.mod.json",
                                        "META-INF/mods.toml",
                                        "META-INF/neoforge.mods.toml")) != {})
    return False


def mod_list(inst) -> list:
    d = Path(instance_dir(inst)) / "mods"
    if not d.exists():
        return []
    out = []
    for p in sorted(d.iterdir(), key=lambda x: x.name.lower()):
        if not _is_mod_path(p):
            continue
        base, suffix = _split_mod_disabled_suffix(p.name)
        enabled = not suffix
        try:
            size = p.stat().st_size if p.is_file() else 0
        except Exception:
            size = 0
        meta = _mod_meta(p)
        meta.update(file=p.name, base=base, path=str(p), enabled=enabled,
                    size=size)
        out.append(meta)
    out.sort(key=lambda x: (x.get("name") or x.get("file") or "").lower())
    return out


def set_mod_enabled(inst, path, enabled: bool) -> str:
    p = Path(path)
    if not p.exists():
        raise RuntimeError("Mod 文件不存在")
    base, suffix = _split_mod_disabled_suffix(p.name)
    is_disabled = bool(suffix)
    if enabled:
        if not is_disabled:
            return str(p)
        target = p.with_name(base)
        if target.exists():
            raise RuntimeError(f"已存在同名文件：{target.name}")
        p.rename(target)
        return str(target)
    if is_disabled:
        return str(p)
    target = p.with_name(p.name + MOD_DISABLED_SUFFIX)
    if target.exists():
        raise RuntimeError(f"已存在同名文件：{target.name}")
    p.rename(target)
    return str(target)


def delete_mod(path) -> None:
    p = Path(path)
    if p.is_dir():
        shutil.rmtree(p, ignore_errors=True)
    elif p.exists():
        p.unlink()


def install_mod_files(inst, paths) -> list:
    """把本地 Mod 文件复制到实例 mods 目录，返回目标路径列表。"""
    d = mods_dir(inst)
    out = []
    for src in paths:
        s = Path(src)
        if not s.is_file():
            continue
        dest = d / s.name
        try:
            shutil.copy2(s, dest)
            out.append(str(dest))
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"安装 {s.name} 失败：{e}") from e
    return out
