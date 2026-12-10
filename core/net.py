"""网络层：带镜像回退的 HTTP 下载，支持批量并发、SHA1 校验与进度回调。"""
import hashlib
import json
import os
import threading
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USER_AGENT = "JiaMCL/1.1 (Minecraft Launcher; Windows)"

# 已校验文件缓存：{绝对路径: "sha1:size"}，避免每次安装重复哈希大文件
_CACHE_LOCK = threading.Lock()
_CACHE = None
_CACHE_DIRTY = False


def _cache_file() -> Path:
    from .config import DATA_DIR
    return DATA_DIR / "verified.json"


def _load_cache() -> dict:
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    data = {}
    try:
        f = _cache_file()
        if f.exists():
            data = json.loads(f.read_text("utf-8"))
    except Exception:
        data = {}
    _CACHE = data if isinstance(data, dict) else {}
    return _CACHE


def _flush_cache() -> None:
    global _CACHE_DIRTY
    with _CACHE_LOCK:
        if not _CACHE_DIRTY or _CACHE is None:
            return
        try:
            _cache_file().write_text(json.dumps(_CACHE, ensure_ascii=False), "utf-8")
            _CACHE_DIRTY = False
        except Exception:
            pass


def _mark_verified(path: Path, sha1: str, size: int) -> None:
    global _CACHE_DIRTY
    cache = _load_cache()
    with _CACHE_LOCK:
        cache[str(path)] = f"{sha1}:{size}"
        _CACHE_DIRTY = True


def _is_verified(path: Path, sha1: str, size: int) -> bool:
    return _load_cache().get(str(path)) == f"{sha1}:{size}"


def sha1_of(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

# 官方地址 -> BMCLAPI 镜像地址
_MIRROR_MAP = [
    ("https://launchermeta.mojang.com", "https://bmclapi2.bangbang93.com"),
    ("https://piston-meta.mojang.com", "https://bmclapi2.bangbang93.com"),
    ("https://launcher.mojang.com", "https://bmclapi2.bangbang93.com"),
    ("https://resources.download.minecraft.net", "https://bmclapi2.bangbang93.com/assets"),
    ("https://libraries.minecraft.net", "https://bmclapi2.bangbang93.com/maven"),
]


def mirror_url(url: str) -> str:
    for src, dst in _MIRROR_MAP:
        if url.startswith(src):
            return dst + url[len(src):]
    return url


def _request(url: str, timeout: int = 30) -> urllib.request.Request:
    return urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
    )


def http_get(url: str, timeout: int = 30, use_mirror: bool = True, retries: int = 2) -> bytes:
    """获取字节内容，镜像失败自动回退官方源。"""
    candidates = []
    m = mirror_url(url)
    if use_mirror and m != url:
        candidates.append(m)
    candidates.append(url)

    last_err = None
    for attempt in range(retries + 1):
        for u in candidates:
            try:
                with urllib.request.urlopen(_request(u, timeout), timeout=timeout) as resp:
                    return resp.read()
            except Exception as e:  # noqa: BLE001
                last_err = e
        if attempt < retries:
            continue
    raise RuntimeError(f"网络请求失败：{url}\n{last_err}")


def get_json(url: str, timeout: int = 30, use_mirror: bool = True) -> dict:
    return json.loads(http_get(url, timeout=timeout, use_mirror=use_mirror).decode("utf-8"))


def download_file(url: str, dest, size=None, use_mirror: bool = True, timeout: int = 40,
                  sha1: str = None) -> Path:
    """下载单个文件。已存在时按大小 + SHA1 判断是否需要重下。"""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        ok_size = (dest.stat().st_size == size) if size else (dest.stat().st_size > 0)
        if ok_size:
            if not sha1:
                return dest
            if _is_verified(dest, sha1, dest.stat().st_size):
                return dest
            try:
                if sha1_of(dest).lower() == sha1.lower():
                    _mark_verified(dest, sha1, dest.stat().st_size)
                    return dest
            except Exception:
                pass
            # 校验不通过，删掉重下
            try:
                dest.unlink()
            except Exception:
                pass

    candidates = []
    m = mirror_url(url)
    if use_mirror and m != url:
        candidates.append(m)
    candidates.append(url)

    last_err = None
    for attempt in range(2):
        for u in candidates:
            tmp = dest.with_suffix(dest.suffix + f".part{threading.get_ident()}")
            try:
                with urllib.request.urlopen(_request(u, timeout), timeout=timeout) as resp, open(tmp, "wb") as f:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                if tmp.stat().st_size == 0:
                    raise RuntimeError("空文件")
                if sha1 and sha1_of(tmp).lower() != sha1.lower():
                    raise RuntimeError("SHA1 校验不通过")
                os.replace(tmp, dest)
                if sha1:
                    _mark_verified(dest, sha1, dest.stat().st_size)
                return dest
            except Exception as e:  # noqa: BLE001
                last_err = e
                try:
                    if tmp.exists():
                        tmp.unlink()
                except Exception:
                    pass
    _flush_cache()
    raise RuntimeError(f"下载失败：{Path(url).name} ({last_err})")


def download_many(tasks, on_progress=None, on_log=None, cancel=None,
                  use_mirror: bool = True, workers: int = 16) -> int:
    """并发下载。tasks: [{url, path, size}]；返回失败数量。"""
    total_bytes = sum((t.get("size") or 0) for t in tasks)
    total_count = len(tasks)
    done_bytes = 0
    done_count = 0
    failed = []
    lock = threading.Lock()
    stop = threading.Event()

    def report():
        if on_progress is None:
            return
        if total_bytes > 0:
            pct = done_bytes / total_bytes
        else:
            pct = done_count / max(1, total_count)
        on_progress(pct, f"{done_count}/{total_count} 个文件")

    def work(t):
        nonlocal done_bytes, done_count
        if stop.is_set():
            return
        try:
            download_file(t["url"], t["path"], t.get("size"), use_mirror=use_mirror,
                          sha1=t.get("sha1"))
        except Exception as e:  # noqa: BLE001
            with lock:
                failed.append((t, str(e)))
            if len(failed) >= 12:
                stop.set()
            return
        with lock:
            done_bytes += t.get("size") or 0
            done_count += 1
            report()

    if on_log:
        on_log(f"开始下载 {total_count} 个文件…")
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(work, tasks))
    _flush_cache()

    if failed:
        for t, err in failed[:4]:
            if on_log:
                on_log(f"[失败] {Path(t['path']).name}: {err}")
        raise RuntimeError(f"有 {len(failed)} 个文件下载失败，请重试或切换下载源")
    return 0


def human_size(n) -> str:
    try:
        n = float(n)
    except Exception:
        return "-"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"