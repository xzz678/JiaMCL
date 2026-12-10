import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\loaders.py")
s = p.read_text("utf-8")

# 1) Forge 版本：promotions 没有时回落到 maven-metadata
old = '''def forge_versions(mc_version: str) -> list:
    try:
        data = get_json(FORGE_PROMO)
    except Exception:
        return []
    promos = data.get("promos") or {}
    out = []
    for key in (f"{mc_version}-recommended", f"{mc_version}-latest"):
        v = promos.get(key)
        if v and v not in out:
            out.append(v)
    return out'''
new = '''def _ver_key(v: str):
    import re
    parts = re.split(r"[.\\-+]", v)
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
    out.sort(key=_ver_key, reverse=True)
    return out


def _http_get(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()'''
assert s.count(old) == 1
s = s.replace(old, new)

# 2) Java 选择：先看加载器自身需求，失败再降级
old = '''def _java_for(mc_version: str) -> tuple:'''
new = '''def _java_for(mc_version: str, want_major: int = 0) -> tuple:'''
s = s.replace(old, new)
old = '''    exe = java_mod.find_java(major, cfg.get("java_path", "")) or \\
        java_mod.find_java(21, "") or java_mod.find_java(17, "")'''
new = '''    if want_major:
        major = max(major, want_major)
    exe = java_mod.find_java(major, cfg.get("java_path", "")) or \\
        java_mod.find_java(21, "") or java_mod.find_java(17, "") or \\
        java_mod.find_java(8, "")'''
assert s.count(old) == 1
s = s.replace(old, new)

# 3) Forge 安装：支持指定目标目录（实例目录），老版本用 Java 8
old = '''def install_forge(mc_version: str, version: str = "", on_progress=None, on_log=None):
    log = on_log or (lambda *_: None)
    version = version or (forge_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"Forge 没有 {mc_version} 的可用版本")
    name = f"forge-{mc_version}-{version}"
    jar = Path(cfg.game_dir) / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        url = f"{FORGE_MAVEN}/{mc_version}-{version}/{name}-installer.jar"
        log(f"[Forge] 下载安装器 {url}")
        _download(url, jar, on_progress)
    java_exe, _ = _java_for(mc_version)
    code = _run_installer(jar, Path(cfg.game_dir), java_exe, log)
    if code != 0:
        raise RuntimeError(f"Forge 安装器退出码 {code}")
    return f"{mc_version}-forge-{version}"'''
new = '''def install_forge(mc_version: str, version: str = "", on_progress=None, on_log=None,
                  game_dir: str = ""):
    log = on_log or (lambda *_: None)
    version = version or (forge_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"Forge 没有 {mc_version} 的可用版本")
    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    name = f"forge-{mc_version}-{version}"
    jar = target / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        url = f"{FORGE_MAVEN}/{mc_version}-{version}/{name}-installer.jar"
        log(f"[Forge] 下载安装器 {url}")
        try:
            _download(url, jar, on_progress)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"下载 Forge 安装器失败：{e}")
    # 1.12.2 及更老版本必须用 Java 8 跑安装器
    want = 8 if _ver_key(mc_version)[:2] <= [1, 12] else 0
    java_exe, major = _java_for(mc_version, want)
    log(f"[Forge] 使用 Java {major}：{java_exe}")
    code = _run_installer(jar, target, java_exe, log)
    if code != 0:
        raise RuntimeError(f"Forge 安装器退出码 {code}（可换个 Java 版本重试）")
    vid = f"{mc_version}-forge-{version}"
    log(f"[Forge] 完成，版本 id：{vid}")
    return vid'''
assert s.count(old) == 1
s = s.replace(old, new)

# 4) NeoForge 版本匹配 1.21.x -> 21.x
old = '''    out = []
    for v in (data.get("versions") or []):
        if v.startswith(mc_version + ".") or v.startswith(mc_version + "-"):
            out.append(v)
    return out'''
new = '''    out = []
    prefixes = [mc_version]
    if mc_version.startswith("1."):
        prefixes.append(mc_version[2:])          # 1.21.1 -> 21.1
    for v in (data.get("versions") or []):
        if any(v.startswith(p + ".") for p in prefixes):
            out.append(v)
    out.sort(key=_ver_key, reverse=True)
    return out'''
assert s.count(old) == 1
s = s.replace(old, new)

# 5) NeoForge 安装支持实例目录
old = '''def install_neoforge(mc_version: str, version: str = "", on_progress=None, on_log=None):
    log = on_log or (lambda *_: None)
    version = version or (neo_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"NeoForge 没有 {mc_version} 的可用版本")
    name = f"neoforge-{version}"
    jar = Path(cfg.game_dir) / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        url = f"{NEO_MAVEN}/{version}/{name}-installer.jar"
        log(f"[NeoForge] 下载安装器 {url}")
        _download(url, jar, on_progress)
    java_exe, _ = _java_for(mc_version)
    code = _run_installer(jar, Path(cfg.game_dir), java_exe, log)
    if code != 0:
        raise RuntimeError(f"NeoForge 安装器退出码 {code}")
    return name'''
new = '''def install_neoforge(mc_version: str, version: str = "", on_progress=None, on_log=None,
                     game_dir: str = ""):
    log = on_log or (lambda *_: None)
    version = version or (neo_versions(mc_version) or [""])[0]
    if not version:
        raise RuntimeError(f"NeoForge 没有 {mc_version} 的可用版本")
    target = Path(game_dir or cfg.game_dir)
    target.mkdir(parents=True, exist_ok=True)
    name = f"neoforge-{version}"
    jar = target / "installers" / f"{name}-installer.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    if not jar.exists():
        url = f"{NEO_MAVEN}/{version}/{name}-installer.jar"
        log(f"[NeoForge] 下载安装器 {url}")
        try:
            _download(url, jar, on_progress)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"下载 NeoForge 安装器失败：{e}")
    java_exe, major = _java_for(mc_version, 21)
    log(f"[NeoForge] 使用 Java {major}：{java_exe}")
    code = _run_installer(jar, target, java_exe, log)
    if code != 0:
        raise RuntimeError(f"NeoForge 安装器退出码 {code}")
    log(f"[NeoForge] 完成，版本 id：{name}")
    return name'''
assert s.count(old) == 1
s = s.replace(old, new)

# 6) 统一入口支持 game_dir
old = '''def install(loader: str, mc_version: str, version: str = "", java_path: str = "",
            on_progress=None, on_log=None) -> str:
    if loader == "fabric":
        return install_fabric(mc_version, version, on_progress, on_log)
    if loader == "quilt":
        return install_quilt(mc_version, version, on_progress, on_log)
    if loader == "forge":
        return install_forge(mc_version, version, on_progress, on_log)
    if loader == "neoforge":
        return install_neoforge(mc_version, version, on_progress, on_log)'''
new = '''def install(loader: str, mc_version: str, version: str = "", java_path: str = "",
            on_progress=None, on_log=None, game_dir: str = "") -> str:
    if loader == "fabric":
        return install_fabric(mc_version, version, on_progress, on_log)
    if loader == "quilt":
        return install_quilt(mc_version, version, on_progress, on_log)
    if loader == "forge":
        return install_forge(mc_version, version, on_progress, on_log, game_dir=game_dir)
    if loader == "neoforge":
        return install_neoforge(mc_version, version, on_progress, on_log, game_dir=game_dir)'''
assert s.count(old) == 1
s = s.replace(old, new)

p.write_text(s, "utf-8")
print("loaders patched")