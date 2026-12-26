"""模组加载器：Fabric / Quilt / Forge / NeoForge / OptiFine。"""
import json
import subprocess
import urllib.request
from pathlib import Path

from . import install, meta
from .config import cfg
from .net import get_json

QUILT = "https://meta.quiltmc.org/v3"
FORGE_PROMO = "https://files.minecraftforge.net/net/minecraftforge/forge/promotions_slim.json"
FORGE_MAVEN = "https://maven.minecraftforge.net/net/minecraftforge/forge"
NEO_VERSIONS = "https://maven.neoforged.net/api/maven/versions/releases/net/neoforged/neoforge"
NEO_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge"
BMCL = "https://bmclapi2.bangbang93.com"
UA = {"User-Agent": "JiaMCL/1.2"}

LOADERS = [
    ("fabric", "Fabric"),
    ("quilt", "Quilt"),
    ("forge", "Forge"),
    ("neoforge", "NeoForge"),
    ("optifine", "OptiFine"),
]


# ------------------------------------------------------------------ Fabric
def fabric_loaders(mc_version: str) -> list:
    try:
        return meta.fabric_loader_versions(mc_version)
    except Exception:
        return []


def install_fabric(mc_version: str, loader: str = "", on_progress=None, on_log=None,
                  game_dir: str = ""):
    log = on_log or (lambda *_: None)
    loader = loader or (fabric_loaders(mc_version) or [""])[0]
    if not loader:
        raise RuntimeError(f"没有找到 {mc_version} 的 Fabric 加载器")
    log(f"[Fabric] 安装 {mc_version} + loader {loader}")
    profile = meta.fabric_profile(mc_version, loader)
    vid = profile.get("id") or f"fabric-loader-{loader}-{mc_version}"
    install.install_version(vid, on_progress=on_progress, on_log=on_log,
                            use_mirror=bool(cfg.get("use_mirror", True)), vj=profile,
                            game_dir=game_dir)
    return vid


# ------------------------------------------------------------------ Quilt
def quilt_loaders(mc_version: str) -> list:
    try:
        data = get_json(f"{QUILT}/versions/loader/{mc_version}")
    except Exception:
        return []
    out = []
    for item in data if isinstance(data, list) else []:
        ver = (item.get("loader") or {}).get("version")
        if ver:
            out.append(ver)
    return out


def install_quilt(mc_version: str, loader: str = "", on_progress=None, on_log=None,
                  game_dir: str = ""):
    log = on_log or (lambda *_: None)
    loader = loader or (quilt_loaders(mc_version) or [""])[0]
    if not loader:
        raise RuntimeError(f"没有找到 {mc_version} 的 Quilt 加载器")
    log(f"[Quilt] 安装 {mc_version} + loader {loader}")
    profile = get_json(f"{QUILT}/versions/loader/{mc_version}/{loader}/profile/json")
    vid = profile.get("id") or f"quilt-loader-{loader}-{mc_version}"
    install.install_version(vid, on_progress=on_progress, on_log=on_log,
                            use_mirror=bool(cfg.get("use_mirror", True)), vj=profile,
                            game_dir=game_dir)
    return vid


# ------------------------------------------------------------------ Forge
def _ver_key(v: str):
    import re
    parts = re.split(r"[.\-+]", v)
    return [int(x) if x.isdigit() else 0 for x in parts[:5]]


def forge_versions(mc_version: str) -> list:
    """先读官方 promotions，缺失时回落到 maven-metadata.xml。"""
    out = []
    try:
        promos = (get_json(FORGE_PROMO) or {}).get("promos") or {}
        for key in (f"{mc_version}-recommended", f"{mc_version}-latest"):
            v = promos.get(key)
            if v and v not in out:
                out.append(v)
    except Exception:
        pass
    if not out:
        try:
            import xml.etree.ElementTree as ET
            raw = _http_get(f"{FORGE_MAVEN}/maven-metadata.xml").decode("utf-8", "replace")
            root = ET.fromstring(raw)
            for node in root.iter("version"):
                text = (node.text or "").strip()
                if text.startswith(mc_version + "-"):
                    v = text[len(mc_version) + 1:]
                    if v not in out:
                        out.append(v)
        except Exception:
            pass
    if not out:
        try:
            for item in get_json(f"{BMCL}/forge/minecraft/{mc_version}") or []:
                v = item.get("version")
                if v and v not in out:
                    out.append(v)
        except Exception:
            pass
    out.sort(key=_ver_key, reverse=True)
    return out


def _http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


# ------------------------------------------------------------ 安装器依赖预下载
def _mirror_urls(url: str) -> list:
    """把官方 maven 地址映射到 BMCL 镜像，作为兜底下载源。"""
    if not url:
        return []
    out = [url]
    path = ""
    for host in ("https://maven.neoforged.net/releases/",
                 "https://maven.minecraftforge.net/",
                 "https://libraries.minecraft.net/",
                 "https://repo1.maven.org/maven2/"):
        if url.startswith(host):
            path = url[len(host):]
            break
    if not path and "://" in url:
        rest = url.split("://", 1)[1]
        path = rest.split("/", 1)[1] if "/" in rest else ""
    if path:
        out.append(f"{BMCL}/maven/{path}")
    return out


def _preseed_installer(jar: Path, game_dir: Path, on_log=None) -> int:
    """按 install_profile.json 把依赖库先下到本地（走镜像），安装器就能跳过联网。"""
    import json as _json
    import zipfile
    log = on_log or (lambda *_: None)
    try:
        with zipfile.ZipFile(jar) as z:
            names = z.namelist()
            prof = None
            for cand in ("install_profile.json", "version.json"):
                if cand in names:
                    prof = _json.loads(z.read(cand).decode("utf-8", "replace"))
                    break
    except Exception:
        return 0
    libs = (prof or {}).get("libraries") or []
    lib_root = game_dir / "libraries"
    from .net import download_file
    ok = 0
    for lib in libs:
        art = ((lib.get("downloads") or {}).get("artifact")) or {}
        path = art.get("path")
        if not path:
            continue
        dest = lib_root / path
        if dest.exists() and dest.stat().st_size > 0:
            ok += 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        for url in _mirror_urls(art.get("url") or ""):
            try:
                download_file(url, dest, use_mirror=False)
                if dest.exists() and dest.stat().st_size > 0:
                    ok += 1
                    break
            except Exception:
                continue
    log(f"[预下载] 依赖库就绪 {ok}/{len(libs)} 个（已走镜像）")
    return ok


def _ensure_profiles(target: Path) -> None:
    """安装器要求目录里存在 launcher_profiles.json，缺了就补空壳。"""
    import json as _json
    f = target / "launcher_profiles.json"
    if not f.exists():
        try:
            f.write_text(_json.dumps({"profiles": {}, "settings": {}, "version": 3}),
                         "utf-8")
        except Exception:
            pass


def _run_installer(jar: Path, game_dir: Path, java_exe: str, on_log) -> int:
    import os
    cmd = [java_exe, "-jar", str(jar), "--installClient", str(game_dir)]
    on_log("[安装器] " + " ".join(cmd))
    flags = 0x08000000 if os.name == "nt" else 0
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            creationflags=flags, text=True, encoding="utf-8",
                            errors="replace")
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            on_log(line)
    return proc.wait()


def _java_for(mc_version: str, want_major: int = 0) -> tuple:
    from . import java as java_mod
    try:
        vj = meta.load_full_version(mc_version, bool(cfg.get("use_mirror", True)))
        major = (vj.get("javaVersion") or {}).get("majorVersion") or 8
    except Exception:
        major = 17
    if want_major:
        major = max(major, want_major)
    exe = java_mod.find_java(major, cfg.get("java_path", "")) or \
        java_mod.find_java(21, "") or java_mod.find_java(17, "") or \
        java_mod.find_java(8, "")
    if not exe:
        raise RuntimeError("需要先安装 Java 才能跑加载器安装器")
    return exe, major


def install_forge(mc_version: str, version: str = "", on_progress=None, on_log=None,
                  game_dir: str = ""):
    log = on_log or (lambda *_: None)
    version = version or (forge_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"Forge 没有 {mc_version} 的可用版本")
    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    _ensure_profiles(target)
    name = f"forge-{mc_version}-{version}"
    jar = target / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        urls = [f"{FORGE_MAVEN}/{mc_version}-{version}/{name}-installer.jar",
                f"{BMCL}/maven/net/minecraftforge/forge/{mc_version}-{version}/"
                f"{name}-installer.jar"]
        _download_installer(urls, jar, on_progress, log)
    # 1.12.2 及更老版本必须用 Java 8 跑安装器
    want = 8 if _ver_key(mc_version)[:2] <= [1, 12] else 0
    _preseed_installer(jar, target, log)
    java_exe, major = _java_for(mc_version, want)
    log(f"[Forge] 使用 Java {major}：{java_exe}")
    code = _run_installer(jar, target, java_exe, log)
    if code != 0:
        raise RuntimeError(f"Forge 安装器退出码 {code}（可换个 Java 版本重试）")
    vid = f"{mc_version}-forge-{version}"
    log(f"[Forge] 完成，版本 id：{vid}")
    return vid


# ------------------------------------------------------------------ NeoForge
def neo_versions(mc_version: str) -> list:
    try:
        data = get_json(NEO_VERSIONS)
    except Exception:
        data = {}
    out = []
    prefixes = [mc_version]
    if mc_version.startswith("1."):
        prefixes.append(mc_version[2:])          # 1.21.1 -> 21.1
    for v in (data.get("versions") or []):
        if any(v.startswith(p + ".") for p in prefixes):
            out.append(v)
    if not out:
        try:
            for item in get_json(f"{BMCL}/neoforge/list/{mc_version}") or []:
                v = item.get("version")
                if v and v not in out:
                    out.append(v)
        except Exception:
            pass
    out.sort(key=_ver_key, reverse=True)
    return out


def install_neoforge(mc_version: str, version: str = "", on_progress=None, on_log=None,
                     game_dir: str = ""):
    log = on_log or (lambda *_: None)
    version = version or (neo_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"NeoForge 没有 {mc_version} 的可用版本")
    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    _ensure_profiles(target)
    name = f"neoforge-{version}"
    jar = target / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        urls = [f"{NEO_MAVEN}/{version}/{name}-installer.jar",
                f"{BMCL}/maven/net/neoforged/neoforge/{version}/{name}-installer.jar"]
        _download_installer(urls, jar, on_progress, log)
    _preseed_installer(jar, target, log)
    java_exe, major = _java_for(mc_version, 21)
    log(f"[NeoForge] 使用 Java {major}：{java_exe}")
    code = _run_installer(jar, target, java_exe, log)
    if code != 0:
        raise RuntimeError(f"NeoForge 安装器退出码 {code}")
    log(f"[NeoForge] 完成，版本 id：{name}")
    return name


# ------------------------------------------------------------------ 其它
def _download(url: str, dest: Path, on_progress=None):
    from .net import download_file
    download_file(url, dest, use_mirror=False)
    if on_progress:
        on_progress(1.0, "安装器已下载")


def _download_installer(urls, dest: Path, on_progress=None, on_log=None):
    """依次尝试官方源与 BMCL 镜像，任意一个成功即可。"""
    log = on_log or (lambda *_: None)
    from .net import download_file
    last = None
    for url in urls:
        try:
            log(f"下载 {url}")
            download_file(url, dest, use_mirror=False)
            if dest.exists() and dest.stat().st_size > 1024:
                if on_progress:
                    on_progress(1.0, "安装器已下载")
                return dest
            last = RuntimeError("文件过小，可能不是安装器")
        except Exception as e:  # noqa: BLE001
            last = e
            log(f"该源失败：{str(e).splitlines()[0][:90]}")
            try:
                if dest.exists():
                    dest.unlink()
            except Exception:
                pass
    raise RuntimeError(f"下载安装器失败：{last}")


def optifine_versions(mc_version: str) -> list:
    """BMCLAPI 上该 MC 版本可用的 OptiFine 列表。"""
    try:
        data = get_json(f"{BMCL}/optifine/{mc_version}")
    except Exception:
        return []
    out = []
    for it in data or []:
        t = it.get("type") or ""
        p = it.get("patch") or ""
        fn = it.get("filename") or ""
        if p:
            out.append({"type": t, "version": p, "filename": fn,
                        "label": f"{t} {p}"})
    return out


def install_optifine(mc_version: str, version: str = "", on_progress=None,
                     on_log=None, game_dir: str = "") -> str:
    log = on_log or (lambda *_: None)
    items = optifine_versions(mc_version)
    if not items:
        raise RuntimeError(f"OptiFine 暂不支持 {mc_version}")
    pick = next((i for i in items if i["version"] == version), items[0])
    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    _ensure_profiles(target)
    jar_name = pick.get("filename") or f"OptiFine_{mc_version}_{pick['type']}_{pick['version']}.jar"
    jar = target / "installers" / jar_name
    urls = [f"{BMCL}/optifine/{mc_version}/{pick['type']}/{pick['version']}"]
    _download_installer(urls, jar, on_progress, log)
    java_exe, _ = _java_for(mc_version)
    log(f"[OptiFine] {mc_version} {pick['label']}，使用 Java：{java_exe}")
    code = _run_installer(jar, target, java_exe, log)
    if code != 0:
        raise RuntimeError(f"OptiFine 安装器退出码 {code}")
    vid = f"OptiFine-{mc_version}-{pick['version']}"
    log(f"[OptiFine] 完成，版本 id：{vid}")
    return vid


def install(loader: str, mc_version: str, version: str = "", java_path: str = "",
            on_progress=None, on_log=None, game_dir: str = "") -> str:
    if loader == "fabric":
        return install_fabric(mc_version, version, on_progress, on_log, game_dir=game_dir)
    if loader == "quilt":
        return install_quilt(mc_version, version, on_progress, on_log, game_dir=game_dir)
    if loader == "forge":
        return install_forge(mc_version, version, on_progress, on_log, game_dir=game_dir)
    if loader == "neoforge":
        return install_neoforge(mc_version, version, on_progress, on_log, game_dir=game_dir)
    if loader == "optifine":
        return install_optifine(mc_version, version, on_progress, on_log, game_dir=game_dir)
    raise RuntimeError(f"不支持的加载器：{loader}")


def versions_for(loader: str, mc_version: str) -> list:
    if loader == "fabric":
        return fabric_loaders(mc_version)
    if loader == "quilt":
        return quilt_loaders(mc_version)
    if loader == "forge":
        return forge_versions(mc_version)
    if loader == "neoforge":
        return neo_versions(mc_version)
    if loader == "optifine":
        return [i["version"] for i in optifine_versions(mc_version)]
    return []