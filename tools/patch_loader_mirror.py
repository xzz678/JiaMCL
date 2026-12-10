import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\loaders.py")
s = p.read_text("utf-8")

s = s.replace('''NEO_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge"''',
'''NEO_MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge"
BMCL = "https://bmclapi2.bangbang93.com"''')

# Forge 版本：加 BMCL 兜底
old = '''    out.sort(key=_ver_key, reverse=True)
    return out


def _http_get'''
new = '''    if not out:
        try:
            for item in get_json(f"{BMCL}/forge/minecraft/{mc_version}") or []:
                v = item.get("version")
                if v and v not in out:
                    out.append(v)
        except Exception:
            pass
    out.sort(key=_ver_key, reverse=True)
    return out


def _http_get'''
assert s.count(old) == 1
s = s.replace(old, new)

# NeoForge 版本：加 BMCL 兜底
old = '''    for v in (data.get("versions") or []):
        if any(v.startswith(p + ".") for p in prefixes):
            out.append(v)
    out.sort(key=_ver_key, reverse=True)
    return out'''
new = '''    for v in (data.get("versions") or []):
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
    return out'''
assert s.count(old) == 1
s = s.replace(old, new)

# 下载器：官方失败自动换 BMCL 镜像
old = '''def _download(url: str, dest: Path, on_progress=None):
    from .net import download_file
    download_file(url, dest, use_mirror=False)
    if on_progress:
        on_progress(1.0, "安装器已下载")'''
new = '''def _download(url: str, dest: Path, on_progress=None):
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
    raise RuntimeError(f"下载安装器失败：{last}")'''
assert s.count(old) == 1
s = s.replace(old, new)

# Forge 用带兜底的下载
old = '''    if not jar.exists():
        url = f"{FORGE_MAVEN}/{mc_version}-{version}/{name}-installer.jar"
        log(f"[Forge] 下载安装器 {url}")
        try:
            _download(url, jar, on_progress)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"下载 Forge 安装器失败：{e}")'''
new = '''    if not jar.exists():
        urls = [f"{FORGE_MAVEN}/{mc_version}-{version}/{name}-installer.jar",
                f"{BMCL}/maven/net/minecraftforge/forge/{mc_version}-{version}/"
                f"{name}-installer.jar"]
        _download_installer(urls, jar, on_progress, log)'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''    if not jar.exists():
        url = f"{NEO_MAVEN}/{version}/{name}-installer.jar"
        log(f"[NeoForge] 下载安装器 {url}")
        try:
            _download(url, jar, on_progress)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"下载 NeoForge 安装器失败：{e}")'''
new = '''    if not jar.exists():
        urls = [f"{NEO_MAVEN}/{version}/{name}-installer.jar",
                f"{BMCL}/maven/net/neoforged/neoforge/{version}/{name}-installer.jar"]
        _download_installer(urls, jar, on_progress, log)'''
assert s.count(old) == 1
s = s.replace(old, new)

p.write_text(s, "utf-8")
print("mirror patch ok")