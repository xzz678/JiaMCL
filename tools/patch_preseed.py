import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\loaders.py")
s = p.read_text("utf-8")

helper = '''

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
'''

if "_preseed_installer" not in s:
    s = s.replace("\n\ndef _ensure_profiles(", helper + "\n\ndef _ensure_profiles(", 1)

# 在跑安装器前预下载
s = s.replace('''    java_exe, major = _java_for(mc_version, want)
    log(f"[Forge] 使用 Java {major}：{java_exe}")''',
'''    _preseed_installer(jar, target, log)
    java_exe, major = _java_for(mc_version, want)
    log(f"[Forge] 使用 Java {major}：{java_exe}")''')
s = s.replace('''    java_exe, major = _java_for(mc_version, 21)
    log(f"[NeoForge] 使用 Java {major}：{java_exe}")''',
'''    _preseed_installer(jar, target, log)
    java_exe, major = _java_for(mc_version, 21)
    log(f"[NeoForge] 使用 Java {major}：{java_exe}")''')

p.write_text(s, "utf-8")
print("preseed added:", "_preseed_installer(jar, target, log)" in s)