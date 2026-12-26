"""Modrinth 整合包（.mrpack）：搜索、下载、铺成一个新实例。

.mrpack 就是一个 zip：
    modrinth.index.json   —— 需要下载的文件清单 + 依赖的 MC 版本/加载器
    overrides/            —— 直接盖进实例目录的配置、地图、资源包
"""
import json
import os
import re
import zipfile
from pathlib import Path

from . import instances, net
from . import mods as mods_api
from .config import DATA_DIR, cfg

LOADER_KEYS = ("fabric-loader", "forge", "neoforge", "quilt-loader")


def search(query: str = "", mc_version: str = "", limit: int = 18,
           sort: str = "downloads", category: str = "") -> dict:
    """整合包列表；按游戏版本 + 分类（优化/冒险/科技…）过滤。"""
    return mods_api.search(query, mc_version=mc_version, loader="", limit=limit,
                           sort=sort, project_type="modpack", category=category)


CATEGORIES = [
    ("", "全部"),
    ("optimization", "性能优化"),
    ("adventure", "冒险"),
    ("multiplayer", "多人"),
    ("technology", "科技"),
    ("magic", "魔法"),
    ("quests", "任务"),
    ("kitchen-sink", "大杂烩"),
    ("lightweight", "轻量"),
]


def versions(project_id: str, mc_version: str = "") -> list:
    return mods_api.project_versions(project_id, mc_version, "")


def latest_version(project_id: str, mc_version: str = "") -> dict:
    vs = versions(project_id, mc_version)
    if not vs:
        raise RuntimeError("这个整合包没有匹配当前游戏版本的版本")
    vs.sort(key=lambda v: v.get("date_published") or "", reverse=True)
    return vs[0]


def _loader_of(deps: dict):
    for key in LOADER_KEYS:
        if deps.get(key):
            return key.replace("-loader", ""), deps[key]
    return "", ""


def _extract_overrides(zf: zipfile.ZipFile, root: Path, on_log=None) -> int:
    count = 0
    for name in zf.namelist():
        for prefix in ("overrides/", "client-overrides/"):
            if not name.startswith(prefix) or name.endswith("/"):
                continue
            rel = name[len(prefix):]
            if not rel or ".." in rel:
                continue
            dest = root / rel
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(name) as src, open(dest, "wb") as out:
                    out.write(src.read())
                count += 1
            except Exception:
                continue
    if on_log and count:
        on_log(f"覆盖文件已铺好：{count} 个")
    return count


def install_version_obj(version: dict, mc_version: str = "", on_progress=None,
                        on_log=None, name_hint: str = "") -> dict:
    """下载指定版本的 .mrpack 并建实例。

    详情页选择某个 Modrinth 版本后走这里；version 可以是 all_versions 的结果
    （带 raw），也可以直接是 Modrinth 的 version 字典。
    """
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda pct, text="": None)
    v = version.get("raw") if "raw" in version else version
    f = mods_api.pick_file(v)
    if not f:
        raise RuntimeError("这个版本没有可下载的整合包文件")
    cache = DATA_DIR / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    pack = cache / (f.get("filename") or f"{v.get('project_id') or 'modpack'}.mrpack")
    log(f"下载整合包 {pack.name}…")
    net.download_file_progress(
        f["url"], pack, f.get("size"),
        on_progress=lambda p, t: prog(0.05 * p, t),
        label=f"下载整合包 {pack.name}")
    return install_file(pack, mc_version, on_progress, on_log, name_hint)


def install(project_id: str, mc_version: str = "", on_progress=None, on_log=None,
            name_hint: str = "") -> dict:
    """下载最新版 .mrpack 并建实例。返回实例 dict。"""
    version = latest_version(project_id, mc_version)
    return install_version_obj(version, mc_version, on_progress, on_log, name_hint)


def install_file(pack, mc_version: str = "", on_progress=None, on_log=None,
                 name_hint: str = "") -> dict:
    """从本地 .mrpack / 整合包 zip 建实例（「安装已有整合包」走这里）。"""
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda pct, text="": None)
    pack = Path(pack)
    if not pack.exists():
        raise RuntimeError("文件不存在")

    with zipfile.ZipFile(pack) as zf:
        if "modrinth.index.json" not in zf.namelist():
            raise RuntimeError("这不是标准的 Modrinth 整合包（缺少 modrinth.index.json）")
        index = json.loads(zf.read("modrinth.index.json").decode("utf-8", "replace"))

        deps = index.get("dependencies") or {}
        game_version = deps.get("minecraft") or mc_version
        loader, loader_ver = _loader_of(deps)

        name = index.get("name") or name_hint or pack.stem
        # 沿用隔离目录：整合包玩法与其它版本互不干扰；目录内仍按
        # versions/<版本>/ 的 PCL 结构存放，之后可在实例页里管理。
        base = instances.root_dir()
        base.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", name).strip(" ._")[:60] or "modpack"
        root = base / slug
        tail = 2
        while root.exists():
            root = base / f"{slug}-{tail}"
            tail += 1
        root.mkdir(parents=True, exist_ok=True)
        instances.ensure_layout(root)

        files = index.get("files") or []
        tasks = []
        skipped = 0
        for item in files:
            downloads = item.get("downloads") or []
            path = item.get("path") or ""
            if not downloads or not path:
                skipped += 1
                continue
            env = item.get("env") or {}
            if env.get("client") == "unsupported":
                skipped += 1
                continue
            tasks.append({
                "url": downloads[0],
                "path": str(root / path),
                "size": item.get("fileSize"),
                "sha1": (item.get("hashes") or {}).get("sha1"),
            })
        if skipped:
            log(f"跳过 {skipped} 个仅服务端文件")

        if tasks:
            net.download_many(tasks, on_progress=lambda pct, text="": prog(0.05 + pct * 0.85, text),
                              on_log=log)
        else:
            log("这个整合包没有额外文件，只有配置")

        prog(0.93, "铺设配置文件")
        _extract_overrides(zf, root, log)

    for sub in ("mods", "resourcepacks", "shaderpacks", "saves"):
        (root / sub).mkdir(parents=True, exist_ok=True)

    # 安装该整合包需要的原版版本与加载器，保证版本可以直接启动
    installed_vid = game_version
    if game_version:
        try:
            from . import install, loaders
            log(f"[实例] 安装 {game_version} 核心…")
            install.install_version(game_version, on_progress=prog, on_log=log,
                                    game_dir=str(root))
            if loader:
                log(f"[实例] 安装 {loader} {loader_ver or ''}…")
                installed_vid = loaders.install(
                    loader, game_version, loader_ver, on_progress=prog, on_log=log,
                    game_dir=str(root))
        except Exception as e:  # noqa: BLE001
            log(f"[实例] 版本/加载器安装跳过：{e}")

    # 激活新实例：启动目录切到整合包的隔离目录，版本指向刚装好的版本。
    # 注意 MOD/配置都铺在根目录，所以默认关闭该版本的版本隔离。
    cfg["game_dir"] = str(root)
    cfg["last_version"] = installed_vid
    cfg.save()
    inst = instances.get(installed_vid) if installed_vid else {}
    note = f"Modrinth 整合包 · {loader or '原版'} {game_version}".strip()
    if inst:
        inst = instances.update(installed_vid, note=note, isolation="off",
                                mc_version=game_version) or inst
    else:
        inst = {"id": installed_vid or "", "name": name, "version": game_version,
                "loader": loader, "loader_version": loader_ver, "note": note,
                "isolation": "off", "dir": str(root)}

    prog(1.0, "完成")
    return inst


def export_instance(inst, dest, name: str = "", version: str = "1.0.0",
                    options: dict = None, on_progress=None, on_log=None) -> str:
    """把版本导出为 Modrinth 整合包（.mrpack），内容放在 overrides/ 里。

    导出的文件不包含游戏本体。Modrinth 规范允许只提供 overrides，因此
    即使没有可联网解析的下载清单，也能被 JiaMCL 的「安装已有整合包」导入。
    """
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda pct, text="": None)
    opts = {"mods": True, "disabled_mods": False, "config": True,
            "resourcepacks": True, "shaderpacks": True, "saves": False,
            "options": True}
    if options:
        opts.update({k: bool(v) for k, v in options.items()})
    root = Path(instances.instance_dir(inst))
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        dest_resolved = dest.resolve()
    except Exception:
        dest_resolved = dest

    entries = []
    seen = set()

    def add_file(p: Path, arc: str):
        try:
            if not p.is_file() or p.resolve() == dest_resolved:
                return
            if arc in seen:
                return
            seen.add(arc)
            entries.append((p, arc, p.stat().st_size))
        except Exception:
            return

    def add_dir(d: Path, arc_prefix: str):
        if not d.is_dir():
            return
        try:
            files = sorted((x for x in d.rglob("*") if x.is_file()),
                           key=lambda x: x.as_posix().lower())
        except Exception:
            return
        for f in files:
            try:
                rel = f.relative_to(d).as_posix()
            except Exception:
                continue
            add_file(f, f"{arc_prefix}/{rel}")

    # Mod：PCL 默认不导出已禁用 Mod；需要时再单独勾选
    mods_dir = root / "mods"
    if mods_dir.is_dir() and (opts.get("mods") or opts.get("disabled_mods")):
        try:
            items = sorted((p for p in mods_dir.iterdir() if p.is_file()),
                           key=lambda p: p.name.lower())
        except Exception:
            items = []
        for f in items:
            disabled = instances.mod_file_is_disabled(f.name)
            if (disabled and opts.get("disabled_mods")) or (
                    not disabled and opts.get("mods")):
                add_file(f, f"overrides/mods/{f.name}")
    if opts.get("config"):
        for sub in ("config", "defaultconfigs"):
            add_dir(root / sub, f"overrides/{sub}")
    if opts.get("resourcepacks"):
        add_dir(root / "resourcepacks", "overrides/resourcepacks")
    if opts.get("shaderpacks"):
        add_dir(root / "shaderpacks", "overrides/shaderpacks")
    if opts.get("saves"):
        add_dir(root / "saves", "overrides/saves")
    if opts.get("options"):
        for leaf in ("options.txt", "optionsof.txt", "optionsshaders.txt"):
            add_file(root / leaf, f"overrides/{leaf}")

    deps = {}
    mc_version = str(inst.get("version") or "").strip()
    if mc_version:
        deps["minecraft"] = mc_version
    loader = str(inst.get("loader") or "").strip().lower()
    loader_version = str(inst.get("loader_version") or "").strip()
    dep_key = instances.LOADER_DEPS.get(loader) or ""
    if dep_key and loader_version:
        deps[dep_key] = loader_version
    elif loader:
        log(f"未识别到 {loader} 的具体版本，导出包不写入加载器依赖")
    index = {
        "formatVersion": 1,
        "game": "minecraft",
        "versionId": str(version or "1.0.0"),
        "name": str(name or inst.get("name") or "Minecraft 整合包"),
        "summary": str(inst.get("note") or "")[:512],
        "files": [],
        "dependencies": deps,
        "overrides": "overrides",
    }
    total = sum(sz for _p, _a, sz in entries) or 0
    done = 0
    log(f"导出整合包：{len(entries)} 个文件，约 {round(total / 1024 / 1024, 1)} MB")
    tmp = dest.with_name(dest.name + ".part")
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("modrinth.index.json",
                        json.dumps(index, ensure_ascii=False, indent=2))
            prog(0.02, "写入整合包清单")
            for i, (src, arc, size) in enumerate(entries, 1):
                zf.write(src, arc)
                done += size
                if total:
                    pct = 0.02 + 0.96 * (done / total)
                else:
                    pct = 0.02 + 0.96 * (i / max(1, len(entries)))
                prog(min(0.99, pct), f"打包 {src.name}")
        os.replace(tmp, dest)
    except Exception:
        try:
            tmp.unlink()
        except Exception:
            pass
        raise
    prog(1.0, "导出完成")
    log(f"已导出到 {dest}")
    return str(dest)
