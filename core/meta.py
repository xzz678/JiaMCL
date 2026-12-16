"""Minecraft 元数据：版本清单、版本 JSON、继承合并、libraries 规则解析、Fabric 支持。"""
import json
import re

from . import net
from .config import META_DIR

MANIFEST_URL = "https://launchermeta.mojang.com/mc/game/version_manifest_v2.json"
MIRROR_MANIFEST = "https://bmclapi2.bangbang93.com/mc/game/version_manifest_v2.json"
VERSION_URL = "https://launchermeta.mojang.com/mc/game/version/{id}/{id}.json"
MIRROR_VERSION = "https://bmclapi2.bangbang93.com/version/{id}/json"
MIRROR_CLIENT = "https://bmclapi2.bangbang93.com/version/{id}/client"

FABRIC_LOADERS = "https://meta.fabricmc.net/v2/versions/loader/{mc}"
FABRIC_PROFILE = "https://meta.fabricmc.net/v2/versions/loader/{mc}/{loader}/profile/json"

FORGE_PROMOS = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json"
FORGE_MAVEN = "https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml"
FORGE_INSTALLER = ("https://maven.minecraftforge.net/net/minecraftforge/forge/"
                   "{mc}-{ver}/forge-{mc}-{ver}-installer.jar")
NEOFORGE_META = "https://maven.neoforged.net/releases/net/neoforged/neoforge/maven-metadata.xml"
NEOFORGE_INSTALLER = ("https://maven.neoforged.net/releases/net/neoforged/neoforge/"
                      "{ver}/neoforge-{ver}-installer.jar")

def _os_info():
    import platform
    if platform.system() == "Darwin":
        return "osx", platform.mac_ver()[0] or "14.0", (
            "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")
    if platform.system() == "Windows":
        return "windows", "10.0", (
            "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")
    return "linux", platform.release() or "6.0", (
        "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64")


OS_NAME, OS_VERSION, OS_ARCH = _os_info()


def _cache(name: str):
    return META_DIR / name


def fetch_manifest(use_mirror: bool = True) -> dict:
    cache = _cache("version_manifest_v2.json")
    urls = [MIRROR_MANIFEST, MANIFEST_URL] if use_mirror else [MANIFEST_URL]
    for u in urls:
        try:
            raw = net.http_get(u, timeout=25)
            data = json.loads(raw.decode("utf-8"))
            if isinstance(data, dict) and data.get("versions"):
                cache.write_bytes(raw)
                return data
        except Exception:
            continue
    if cache.exists():
        try:
            return json.loads(cache.read_text("utf-8"))
        except Exception:
            pass
    raise RuntimeError("无法获取 Minecraft 版本列表，请检查网络连接")


def fetch_version_json(version_id: str, url: str = None, use_mirror: bool = True) -> dict:
    cache = _cache(f"{version_id}.json")
    urls = []
    if use_mirror:
        urls.append(MIRROR_VERSION.format(id=version_id))
    if url:
        urls.append(url)
    urls.append(VERSION_URL.format(id=version_id))
    for u in urls:
        try:
            raw = net.http_get(u, timeout=25)
            data = json.loads(raw.decode("utf-8"))
            if isinstance(data, dict) and data.get("id"):
                cache.write_text(json.dumps(data), "utf-8")
                return data
        except Exception:
            continue
    if cache.exists():
        try:
            return json.loads(cache.read_text("utf-8"))
        except Exception:
            pass
    raise RuntimeError(f"无法获取版本 {version_id} 的元数据")


def is_allowed(rules, features=None) -> bool:
    """按 Mojang 规则判断是否在 Windows 上启用。"""
    if not rules:
        return True
    features = features or {}
    allowed = False
    for rule in rules:
        action = rule.get("action", "disallow")
        os_rule = rule.get("os") or {}
        match = True
        if "name" in os_rule and os_rule["name"] != OS_NAME:
            match = False
        if match and "arch" in os_rule and os_rule["arch"] not in (OS_ARCH, "x86", "arm64"):
            match = False
        if match and "version" in os_rule:
            try:
                if not re.search(os_rule["version"], OS_VERSION):
                    match = False
            except re.error:
                match = False
        if match:
            for k, v in (rule.get("features") or {}).items():
                if bool(features.get(k, False)) != bool(v):
                    match = False
        if match:
            allowed = action == "allow"
    return allowed


def lib_path(name: str) -> str:
    """group:artifact:version[:classifier][@ext] -> 相对路径"""
    ext = "jar"
    if "@" in name:
        name, ext = name.split("@", 1)
    parts = name.split(":")
    group, artifact, version = parts[0], parts[1], parts[2]
    classifier = parts[3] if len(parts) > 3 else None
    filename = f"{artifact}-{version}" + (f"-{classifier}" if classifier else "") + f".{ext}"
    return "/".join(group.split(".")) + f"/{artifact}/{version}/{filename}"


def _native_artifact(lib: dict):
    natives = lib.get("natives") or {}
    key = natives.get(OS_NAME)
    if not key:
        return None
    arch = "arm64" if OS_ARCH == "arm64" else "64"
    key = key.replace("${arch}", arch)
    # macOS 的 arm64 版本在现代 manifest 里常写成 natives-osx-arm64
    if OS_NAME == "osx" and OS_ARCH == "arm64":
        downloads = lib.get("downloads") or {}
        classifiers = downloads.get("classifiers") or {}
        alt = key.replace("osx", "osx-arm64") if "arm64" not in key else key
        if alt in classifiers and classifiers[alt].get("url"):
            key = alt
    downloads = lib.get("downloads") or {}
    classifiers = downloads.get("classifiers") or {}
    if key in classifiers and classifiers[key].get("url"):
        return classifiers[key]
    # 旧版本：名称里带 classifier，直接拼 maven 路径
    name = lib.get("name") or ""
    if not name:
        return None
    base = lib.get("url") or "https://libraries.minecraft.net/"
    if not base.endswith("/"):
        base += "/"
    path = lib_path(f"{name}:{key}")
    return {"path": path, "url": base + path, "size": None}


def libraries_for(vj: dict, features=None):
    """返回 (artifacts, natives)，两者都是 [{path,url,size}]"""
    artifacts, natives = [], []
    seen = set()
    for lib in vj.get("libraries", []):
        if not is_allowed(lib.get("rules"), features):
            continue
        name = lib.get("name", "")
        base = lib.get("url") or "https://libraries.minecraft.net/"
        if not base.endswith("/"):
            base += "/"
        downloads = lib.get("downloads") or {}
        art = downloads.get("artifact")
        if art and art.get("url"):
            path = art.get("path") or lib_path(name)
            if path not in seen:
                seen.add(path)
                artifacts.append({"path": path, "url": art["url"],
                                  "size": art.get("size")})
        elif name:
            path = lib_path(name)
            if path not in seen:
                seen.add(path)
                artifacts.append({"path": path, "url": base + path, "size": None})
        nat = _native_artifact(lib)
        if nat:
            natives.append(nat)
    return artifacts, natives


def merge_version(parent: dict, child: dict) -> dict:
    out = dict(parent)
    for k, v in child.items():
        if k in ("libraries", "arguments"):
            continue
        out[k] = v
    child_libs = child.get("libraries") or []
    child_names = {l.get("name") for l in child_libs if l.get("name")}
    libs = [l for l in (parent.get("libraries") or []) if l.get("name") not in child_names]
    libs.extend(child_libs)
    out["libraries"] = libs

    pargs = parent.get("arguments") or {}
    cargs = child.get("arguments") or {}
    out["arguments"] = {
        "game": list(pargs.get("game") or []) + list(cargs.get("game") or []),
        "jvm": list(pargs.get("jvm") or []) + list(cargs.get("jvm") or []),
    }
    return out


def load_full_version(version_id: str, use_mirror: bool = True) -> dict:
    """加载版本 JSON 并处理 inheritsFrom（Fabric 等）。"""
    return full_from_json(fetch_version_json(version_id, use_mirror=use_mirror),
                          use_mirror=use_mirror, root_id=version_id)


def full_from_json(vj: dict, use_mirror: bool = True, root_id: str = None) -> dict:
    """把带 inheritsFrom 的版本 JSON 与父版本合并。"""
    cur = dict(vj)
    seen = set()
    if root_id:
        seen.add(root_id)
    while cur.get("inheritsFrom"):
        pid = cur["inheritsFrom"]
        if pid in seen:
            break
        seen.add(pid)
        parent = fetch_version_json(pid, use_mirror=use_mirror)
        inner_seen = set(seen)
        while parent.get("inheritsFrom") and parent["inheritsFrom"] not in inner_seen:
            gp = parent["inheritsFrom"]
            inner_seen.add(gp)
            parent = merge_version(fetch_version_json(gp, use_mirror=use_mirror), parent)
        cur = merge_version(parent, cur)
        cur.pop("inheritsFrom", None)
    if root_id:
        cur["id"] = root_id
    return cur


# ---------------- Fabric ----------------

def fabric_loader_versions(mc_version: str) -> list:
    data = net.get_json(FABRIC_LOADERS.format(mc=mc_version), timeout=20)
    out = []
    for item in data:
        loader = item.get("loader") or {}
        if loader.get("stable"):
            out.append(loader["version"])
    return out


def fabric_profile(mc_version: str, loader_version: str = None) -> dict:
    if not loader_version:
        versions = fabric_loader_versions(mc_version)
        if not versions:
            raise RuntimeError(f"Fabric 暂不支持 {mc_version}")
        loader_version = versions[0]
    url = FABRIC_PROFILE.format(mc=mc_version, loader=loader_version)
    return net.get_json(url, timeout=25)


def normalize_version_id(vid: str) -> str:
    return (vid or "").strip()


# ---------------- Forge / NeoForge ----------------

def forge_versions(mc_version: str) -> list:
    """该 MC 版本可用的 Forge 版本；先查 promotions，超时再退回 maven 元数据。"""
    out = []
    try:
        data = net.get_json(FORGE_PROMOS, timeout=10)
        promos = data.get("promos") or {}
        rec = promos.get(f"{mc_version}-recommended")
        latest = promos.get(f"{mc_version}-latest")
        if rec:
            out.append(rec)
        if latest and latest not in out:
            out.append(latest)
        if out:
            return out
    except Exception:
        pass
    try:
        text = net.http_get(FORGE_MAVEN, timeout=25).decode("utf-8", "ignore")
    except Exception:
        return out
    prefix = mc_version + "-"
    vers = []
    for m in re.finditer(r"<version>([^<]+)</version>", text):
        v = m.group(1).strip()
        if v.startswith(prefix):
            vers.append(v[len(prefix):])

    def key(v):
        return [int(x) for x in re.findall(r"\d+", v)] or [0]
    vers.sort(key=key)
    return vers[-1:] + [v for v in vers[:-1][::-1][:3]]


def neoforge_versions(mc_version: str) -> list:
    """NeoForge 版本号规则：1.20.4 → 20.4.x，1.21.1 → 21.1.x。"""
    try:
        text = net.http_get(NEOFORGE_META, timeout=25).decode("utf-8", "ignore")
    except Exception:
        return []
    prefix = mc_version[2:] if mc_version.startswith("1.") else mc_version
    if "." not in prefix:
        prefix = prefix + ".0"
    out = []
    for m in re.finditer(r"<version>([^<]+)</version>", text):
        v = m.group(1).strip()
        base = v.split("-")[0]
        if base.startswith(prefix + "."):
            out.append(base)
    vers = []
    for v in out:
        if v not in vers:
            vers.append(v)
    return vers[-4:][::-1]