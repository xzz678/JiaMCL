"""Java 运行时检测与自动下载（Adoptium Temurin）。"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from . import net
from .config import DATA_DIR, JAVA_DIR

CREATE_NO_WINDOW = 0x08000000
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
ADOPTIUM = ("https://api.adoptium.net/v3/assets/latest/{major}/hotspot"
            "?os={os}&architecture={arch}&image_type={kind}&vendor=eclipse")


def _adoptium_url(major: int, kind: str) -> str:
    """按当前平台拼 Adoptium 的资产查询地址。"""
    if IS_MAC:
        arch = "aarch64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
        return ADOPTIUM.format(major=major, os="mac", arch=arch, kind="jdk")
    if IS_WIN:
        return ADOPTIUM.format(major=major, os="windows", arch="x64", kind=kind)
    arch = "aarch64" if platform.machine().lower() in ("aarch64", "arm64") else "x64"
    return ADOPTIUM.format(major=major, os="linux", arch=arch, kind=kind)


def _no_window():
    if os.name == "nt":
        return CREATE_NO_WINDOW
    return 0


def parse_major(version_output: str) -> int:
    """从 java -version 输出解析主版本号。"""
    m = re.search(r'version "(\d+)\.(\d+)', version_output)
    if m and m.group(1) == "1":
        return int(m.group(2))
    m = re.search(r'version "(\d+)', version_output)
    if m:
        return int(m.group(1))
    m = re.search(r'major\s+version:\s*(\d+)', version_output)
    if m:
        return int(m.group(1))
    return 0


def probe_java(exe) -> dict:
    exe = str(exe)
    if not Path(exe).exists():
        return None
    try:
        out = subprocess.run(
            [exe, "-version"], capture_output=True, text=True, timeout=12,
            creationflags=_no_window(), errors="replace",
        )
        text = (out.stdout or "") + (out.stderr or "")
        major = parse_major(text)
        first_line = next((l.strip() for l in text.splitlines() if l.strip()), "")
        if major:
            return {"exe": exe, "major": major, "version": first_line}
    except Exception:
        return None
    return None


def _candidate_exes():
    exes = []
    which_java = shutil.which("java")
    if which_java:
        exes.append(Path(which_java))

    roots = []
    env_home = os.environ.get("JAVA_HOME")
    if env_home:
        roots.append(Path(env_home))

    if IS_MAC:
        home = Path.home()
        for pattern in ("/Library/Java/JavaVirtualMachines/*/Contents/Home",
                        str(home / "Library/Java/JavaVirtualMachines/*/Contents/Home"),
                        "/opt/homebrew/opt/openjdk*/libexec/openjdk.jdk/Contents/Home",
                        "/opt/homebrew/opt/openjdk*",
                        "/usr/local/opt/openjdk*/libexec/openjdk.jdk/Contents/Home",
                        "/opt/homebrew/Cellar/openjdk*/*/libexec/openjdk.jdk/Contents/Home"):
            roots.extend(Path("/").glob(pattern.lstrip("/")) if pattern.startswith("/")
                         else [Path(pattern)])
        try:
            out = subprocess.run(["/usr/libexec/java_home"], capture_output=True,
                                 text=True, timeout=8)
            if out.returncode == 0 and out.stdout.strip():
                roots.append(Path(out.stdout.strip()))
        except Exception:
            pass
        roots.append(Path.home() / "Library" / "Application Support" / "minecraft" / "runtime")
    elif IS_WIN:
        for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if not base:
                continue
            for sub in ("Java", r"Eclipse Adoptium", r"Programs\Eclipse Adoptium",
                        r"Microsoft\jdk", r"Amazon Corretto", r"Zulu", r"Semeru"):
                roots.append(Path(base) / sub)
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(Path(appdata) / ".minecraft" / "runtime")
    else:
        for pattern in ("/usr/lib/jvm/*", "/opt/*jdk*", "/opt/java/*"):
            roots.extend(Path("/").glob(pattern.lstrip("/")))

    roots.append(JAVA_DIR)

    patterns = (("bin/javaw.exe", "*/bin/javaw.exe", "*/*/bin/javaw.exe",
                 "*/*/*/bin/javaw.exe", "*/bin/java.exe", "*/*/bin/java.exe",
                 "*/*/*/bin/java.exe")
                if IS_WIN else
                ("bin/java", "*/bin/java", "*/*/bin/java", "*/*/*/bin/java",
                 "*/*/*/*/bin/java"))
    for root in roots:
        try:
            if not root.exists():
                continue
            for pattern in patterns:
                exes.extend(root.glob(pattern))
        except Exception:
            continue
    return exes


_cache_javas = None


def cached_javas():
    """已经检测到的 Java 列表；还没检测过时返回 None（不触发扫描）。"""
    return _cache_javas


def detect_javas(refresh: bool = False) -> list:
    global _cache_javas
    if _cache_javas is not None and not refresh:
        return _cache_javas
    found = {}
    seen_dirs = set()
    for exe in _candidate_exes():
        try:
            # 同一安装目录下的 java.exe / javaw.exe 视为同一个运行时
            key = os.path.normcase(os.path.realpath(str(Path(exe).parent)))
        except Exception:
            key = str(exe)
        if key in seen_dirs:
            continue
        seen_dirs.add(key)
        info = probe_java(exe)
        if info:
            found[str(exe)] = info
    result = sorted(found.values(), key=lambda x: (-x["major"], x["exe"]))
    _cache_javas = result
    return result


def find_java(major: int, preferred: str = "") -> str:
    if preferred and Path(preferred).exists():
        info = probe_java(preferred)
        if info and (not major or info["major"] >= major):
            return preferred
    javas = detect_javas()
    exact = [j for j in javas if j["major"] == major]
    if exact:
        return exact[0]["exe"]
    newer = [j for j in javas if j["major"] >= major and j["major"] <= major + 3]
    if newer:
        return newer[0]["exe"]
    if javas and not major:
        return javas[0]["exe"]
    return ""


def _download_with_progress(url, dest: Path, on_progress=None, on_log=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": net.USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        got = 0
        with open(tmp, "wb") as f:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if on_progress and total:
                    on_progress(min(0.99, got / total),
                                f"{net.human_size(got)} / {net.human_size(total)}")
    os.replace(tmp, dest)


def download_java(major: int, on_progress=None, on_log=None) -> str:
    """下载并解压指定主版本的 JRE，返回 javaw.exe 路径。"""
    try:
        from . import java as _self  # noqa: F401
    except Exception:
        pass
    info = None
    for kind in ("jre", "jdk"):
        url = _adoptium_url(major, kind)
        try:
            data = json.loads(net.http_get(url, timeout=30, use_mirror=False).decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if on_log:
                on_log(f"Java {major} 信息获取失败（{kind}）：{e}")
            continue
        if isinstance(data, list) and data:
            pkg = (data[0].get("binary") or {}).get("package") or {}
            if pkg.get("link"):
                info = pkg
                if on_log:
                    on_log(f"找到 Java {major}：{pkg.get('name')}（{net.human_size(pkg.get('size'))}）")
                break
    if not info:
        raise RuntimeError(f"Adoptium 上没有可用的 Java {major} 安装包")

    name = info.get("name") or f"java{major}"
    is_tar = name.endswith(".tar.gz") or name.endswith(".tgz")
    target = JAVA_DIR / (name.replace(".tar.gz", "").replace(".tgz", "").replace(".zip", ""))
    if target.exists():
        exe = _find_exe(target)
        if exe:
            return exe

    if on_log:
        on_log(f"开始下载 Java {major}…")
    zip_path = JAVA_DIR / name
    _download_with_progress(info["link"], zip_path, on_progress, on_log)

    if on_log:
        on_log("正在解压 Java…")
    if on_progress:
        on_progress(0.99, "解压中")
    tmp_dir = JAVA_DIR / (target.name + "_tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    if is_tar:
        with tarfile.open(zip_path, "r:gz") as tf:
            tf.extractall(tmp_dir)
    else:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp_dir)
    entries = [p for p in tmp_dir.iterdir()]
    root = entries[0] if len(entries) == 1 and entries[0].is_dir() else tmp_dir
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    shutil.move(str(root), str(target))
    shutil.rmtree(tmp_dir, ignore_errors=True)
    try:
        zip_path.unlink()
    except Exception:
        pass

    detect_javas(refresh=True)
    exe = _find_exe(target)
    if not exe:
        raise RuntimeError("Java 解压完成但未找到 java 可执行文件")
    if on_progress:
        on_progress(1.0, "完成")
    return exe


def _find_exe(root: Path):
    names = ("javaw.exe", "java.exe") if IS_WIN else ("java",)
    for name in names:
        p = root / "bin" / name
        if p.exists():
            return str(p)
    for p in root.rglob(names[-1]):
        if p.is_file():
            return str(p)
    return ""