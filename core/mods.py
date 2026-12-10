"""Modrinth 模组检索与下载。"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

from . import net

MODRINTH = "https://api.modrinth.com/v2"
UA = "SakuraLauncher/1.0 (+https://modrinth.com) MinecraftLauncher"


def _req(url: str, timeout: int = 25):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return resp.read()


def _get_json(url: str, timeout: int = 25):
    return json.loads(_req(url, timeout).decode("utf-8"))


def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance", project_type: str = "mod",
           category: str = "") -> dict:
    pt = project_type or "mod"
    facets = [[f"project_type:{pt}"]]
    if mc_version:
        facets.append([f"versions:{mc_version}"])
    if loader and pt == "mod":
        facets.append([f"categories:{loader}"])
    if category:
        facets.append([f"categories:{category}"])
    params = {
        "query": query or "",
        "limit": str(limit),
        "offset": str(offset),
        "index": sort,
        "facets": json.dumps(facets, ensure_ascii=False),
    }
    url = f"{MODRINTH}/search?" + urllib.parse.urlencode(params)
    try:
        data = _get_json(url)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"模组搜索失败：{e}")
    hits = []
    for h in data.get("hits", []):
        hits.append({
            "id": h.get("project_id"),
            "slug": h.get("slug"),
            "title": h.get("title"),
            "description": h.get("description"),
            "icon": h.get("icon_url"),
            "downloads": h.get("downloads", 0),
            "author": h.get("author"),
            "categories": h.get("categories", []),
            "versions": h.get("versions", []),
            "updated": h.get("date_modified") or h.get("date_created") or "",
            "source": "Modrinth",
        })
    return {"hits": hits, "total": data.get("total_hits", len(hits))}


def project_versions(project_id: str, mc_version: str = "", loader: str = "") -> list:
    params = {}
    if mc_version:
        params["game_versions"] = json.dumps([mc_version])
    if loader:
        params["loaders"] = json.dumps([loader])
    url = f"{MODRINTH}/project/{project_id}/version"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        return _get_json(url)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取模组版本失败：{e}")


def pick_file(version: dict) -> dict:
    files = version.get("files") or []
    for f in files:
        if f.get("primary"):
            return f
    return files[0] if files else None


def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None, project_type: str = "mod",
                instance_dir=None) -> Path:
    """下载并安装到实例对应目录（mods / resourcepacks / shaderpacks / datapacks）。"""
    log = on_log or (lambda *_: None)
    versions = project_versions(project_id, mc_version, loader)
    if not versions:
        raise RuntimeError("没有匹配当前游戏版本的文件，换个版本或加载器再试")
    versions.sort(key=lambda v: v.get("date_published") or "", reverse=True)
    version = versions[0]
    f = pick_file(version)
    if not f:
        raise RuntimeError("该版本没有可下载文件")
    sub = {"mod": "mods", "resourcepack": "resourcepacks",
           "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        base = None
        try:
            from . import instances
            inst = instances.current()
            if inst:
                base = instances.instance_dir(inst)
        except Exception:
            base = None
        if base is None:
            from .config import cfg
            base = Path(cfg.game_dir)
        mods_dir = Path(base) / sub
    mods_dir.mkdir(parents=True, exist_ok=True)
    dest = mods_dir / f.get("filename", "mod.jar")
    log(f"下载 {dest.name}（{net.human_size(f.get('size'))}）…")
    net.download_file(f["url"], dest, f.get("size"), use_mirror=False)
    log(f"已安装到 {dest}")
    return dest


def fetch_icon(url: str, timeout: int = 15) -> bytes:
    if not url:
        return b""
    try:
        r = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.read(2 * 1024 * 1024)
    except Exception:
        return b""

def project(project_id: str) -> dict:
    """获取项目详情（简介 body、图集、下载量、分类、链接）。"""
    try:
        d = _get_json(f"{MODRINTH}/project/{project_id}")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取详情失败：{e}")
    return {
        "id": d.get("id"),
        "slug": d.get("slug"),
        "title": d.get("title"),
        "description": d.get("description"),
        "body": d.get("body") or "",
        "icon": d.get("icon_url"),
        "downloads": d.get("downloads", 0),
        "followers": d.get("followers", 0),
        "author": (d.get("team") or project_id),
        "categories": d.get("categories", []),
        "loaders": d.get("loaders", []),
        "game_versions": d.get("game_versions", []),
        "gallery": [g.get("url") for g in (d.get("gallery") or []) if g.get("url")],
        "license": (d.get("license") or {}).get("name"),
        "source_url": d.get("source_url"),
        "issues_url": d.get("issues_url"),
    }


def all_versions(project_id: str, mc_version: str = "", loader: str = "") -> list:
    """列出所有版本（含游戏版本、加载器、发布时间），用于详情页选版本。"""
    try:
        raw = _get_json(f"{MODRINTH}/project/{project_id}/version")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取版本列表失败：{e}")
    out = []
    for v in raw:
        gvs = v.get("game_versions") or []
        lds = v.get("loaders") or []
        if mc_version and mc_version not in gvs:
            continue
        if loader and loader not in lds:
            continue
        f = pick_file(v)
        out.append({
            "id": v.get("id"),
            "name": v.get("name") or v.get("version_number"),
            "version_number": v.get("version_number"),
            "game_versions": gvs,
            "loaders": lds,
            "date": (v.get("date_published") or "")[:10],
            "channel": v.get("version_type") or "release",
            "downloads": v.get("downloads", 0),
            "filename": (f or {}).get("filename"),
            "size": (f or {}).get("size"),
            "url": (f or {}).get("url"),
            "raw": v,
        })
    out.sort(key=lambda x: x["date"], reverse=True)
    return out


def target_dir(project_type: str = "mod", mods_dir=None) -> Path:
    sub = {"mod": "mods", "resourcepack": "resourcepacks",
           "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
    if mods_dir:
        return Path(mods_dir)
    base = None
    try:
        from . import instances
        inst = instances.current()
        if inst:
            base = instances.instance_dir(inst)
    except Exception:
        base = None
    if base is None:
        from .config import cfg
        base = Path(cfg.game_dir)
    return Path(base) / sub


def install_version_obj(version: dict, project_type: str = "mod",
                        mods_dir=None, on_log=None) -> Path:
    """按版本字典（all_versions 的 raw）下载安装指定版本。"""
    log = on_log or (lambda *_: None)
    v = version.get("raw") if "raw" in version else version
    f = pick_file(v)
    if not f:
        raise RuntimeError("该版本没有可下载文件")
    d = target_dir(project_type, mods_dir)
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f.get("filename", "download.jar")
    log(f"下载 {dest.name}（{net.human_size(f.get('size'))}）…")
    net.download_file(f["url"], dest, f.get("size"), use_mirror=False)
    log(f"已安装到 {dest}")
    return dest
