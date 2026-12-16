"""Modrinth 整合包（.mrpack）：搜索、下载、铺成一个新实例。

.mrpack 就是一个 zip：
    modrinth.index.json   —— 需要下载的文件清单 + 依赖的 MC 版本/加载器
    overrides/            —— 直接盖进实例目录的配置、地图、资源包
"""
import json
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


def install(project_id: str, mc_version: str = "", on_progress=None, on_log=None,
            name_hint: str = "") -> dict:
    """下载 .mrpack 并建实例。返回实例 dict。"""
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda pct, text="": None)

    version = latest_version(project_id, mc_version)
    f = mods_api.pick_file(version)
    if not f:
        raise RuntimeError("这个版本没有可下载的整合包文件")

    cache = DATA_DIR / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    pack = cache / (f.get("filename") or f"{project_id}.mrpack")
    log(f"下载整合包 {pack.name}…")
    prog(0.02, "下载整合包")
    net.download_file(f["url"], pack, f.get("size"))
    return install_file(pack, mc_version, on_progress, on_log, name_hint)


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
        inst = instances.create(
            name, version=game_version, loader=loader,
            note=f"Modrinth 整合包 · {loader or '原版'} {game_version}".strip())
        root = instances.instance_dir(inst)
        root.mkdir(parents=True, exist_ok=True)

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

    # 安装该实例需要的原版版本与加载器，保证实例可以直接启动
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

    # 激活新实例：启动目录切到实例目录，版本指向刚装好的版本
    instances.update(inst["id"], version=installed_vid, loader=loader)
    instances.set_current(inst["id"])
    cfg["game_dir"] = str(root)
    cfg["last_version"] = installed_vid
    cfg.save()

    prog(1.0, "完成")
    return instances.get(inst["id"]) or inst
