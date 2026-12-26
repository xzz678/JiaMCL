"""网络层：PCL 下载模块的 Python 移植版。

PCL2 的下载器用全局 64 个下载线程动态切分 HTTP Range，小文件则直接整文件
流式下载。这里保留同样的全局并发模型：

- 官方源 + BMCLAPI / 模组站镜像多候选，坏源自动拉黑
- 所有文件共用全局下载槽（默认 64）；小文件并发整文件下载
- 大文件按 HTTP Range 切成最多 64 段并用全局 Range 池并发下载
- 探测只发一次 bytes=0-0，不再 HEAD + GET 两次请求；小文件不探测
- 读流逐片超时 + 慢断保护；分片 .part 断点续传
- 下载前磁盘空间预检；合并后尺寸 / SHA1 校验，失败可整体重试一次
- 对外接口保持兼容：http_get / get_json / download_file / download_many
"""
import hashlib
import json
import os
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

USER_AGENT = "JiaMCL/1.8.19 (Minecraft Launcher; Windows)"

# PCL 的 ToolDownloadThread 默认 63，NetTaskThreadLimit = 设置值 + 1 = 64。
# 所有并发下载（文件级 + Range 分片）共享这个全局下载槽，而不是每个文件各开
# 一个线程池、把并发限制在 4 或 8。
DOWNLOAD_THREADS = max(4, min(128, int(os.environ.get("JIAMCL_DOWNLOAD_THREADS", "64"))))
# 大文件分片阈值；超过后用 HTTP Range 并发
SPLIT_MIN = 512 * 1024
# 单个 Range 分片的最小大小（小文件会合成更少的段）
RANGE_CHUNK_MIN = 512 * 1024
# 读流缓冲：PCL2 用 16KB，这里适当放大以降低 Python 循环开销
READ_BUF = 64 * 1024
# 距上次收到数据超过该秒数即判定慢断
STALL_SECONDS = 8
# 连接 / 单次读超时（秒）
CONNECT_TIMEOUT = 20
# 落盘预留空间
DISK_HEADROOM = 5 * 1024 * 1024

# 全局连接槽：覆盖小文件流式下载 + 大文件所有 Range 分片。文件调度线程只负责
# 探测 / 提交 / 等待，不占用下载槽，因此不会和 Range 分片互相死锁。
_DL_SLOTS = threading.BoundedSemaphore(DOWNLOAD_THREADS)
# 文件级调度池（下载很多小文件时直接并发读流）与 Range 分片池分开，避免
# 文件线程等待分片 future 时占满分片池。
_FILE_POOL = ThreadPoolExecutor(max_workers=DOWNLOAD_THREADS,
                                thread_name_prefix="jiamcl-file")
_RANGE_POOL = ThreadPoolExecutor(max_workers=DOWNLOAD_THREADS,
                                 thread_name_prefix="jiamcl-range")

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


# ---------------------------------------------------------------------------
# 镜像源映射（对齐 PCL2：BMCLAPI 的 maven / libraries / assets 路径，
# 以及 Modrinth / CurseForge 的第三方镜像）
# ---------------------------------------------------------------------------

_HOST_MAP = [
    # (原始 host, 镜像 host, 镜像路径前缀)
    ("resources.download.minecraft.net", "bmclapi2.bangbang93.com", "/assets"),
    ("libraries.minecraft.net", "bmclapi2.bangbang93.com", "/maven"),
    ("piston-data.mojang.com", "bmclapi2.bangbang93.com", ""),
    ("piston-meta.mojang.com", "bmclapi2.bangbang93.com", ""),
    ("launcher.mojang.com", "bmclapi2.bangbang93.com", ""),
    ("launchermeta.mojang.com", "bmclapi2.bangbang93.com", ""),
    ("api.modrinth.com", "mod.mcimirror.top", "/modrinth"),
    ("cdn.modrinth.com", "mod.mcimirror.top", ""),
    ("api.curseforge.com", "mod.mcimirror.top", "/curseforge"),
    ("edge.forgecdn.net", "mod.mcimirror.top", ""),
    ("mediafilez.forgecdn.net", "mod.mcimirror.top", ""),
    ("media.forgecdn.net", "mod.mcimirror.top", ""),
    ("maven.minecraftforge.net", "bmclapi2.bangbang93.com", "/maven"),
]

# NeoForge Maven：/releases 路径整体替换为 BMCLAPI /maven
_NEOFORGE_OLD = "maven.neoforged.net/releases"
_NEOFORGE_NEW = "bmclapi2.bangbang93.com/maven"


def _mirror_variants(url: str) -> list:
    """把官方地址转换成镜像地址列表（不含原地址，自动去重）。"""
    parsed = urllib.parse.urlparse(url)
    host = parsed.hostname or ""
    path = parsed.path or ""
    out = []

    if _NEOFORGE_OLD in url:
        nf = url.replace(_NEOFORGE_OLD, _NEOFORGE_NEW)
        if nf != url and nf not in out:
            out.append(nf)
    for src_host, dst_host, prefix in _HOST_MAP:
        if host == src_host:
            variant = urllib.parse.urlunparse((
                "https", dst_host, prefix + path, parsed.params, parsed.query, ""
            ))
            if variant != url and variant not in out:
                out.append(variant)
    return out


def mirror_url(url: str) -> str:
    """返回第一个镜像地址；无镜像时原样返回。"""
    variants = _mirror_variants(url)
    return variants[0] if variants else url


def _candidates(url: str, use_mirror: bool) -> list:
    if not use_mirror:
        return [url]
    variants = _mirror_variants(url)
    candidates = variants + [url]
    # 去重保序
    seen = set()
    result = []
    for u in candidates:
        if u not in seen:
            seen.add(u)
            result.append(u)
    return result


# ---------------------------------------------------------------------------
# 异常类型
# ---------------------------------------------------------------------------

class _SourceDead(Exception):
    """该下载源本次不可用（416/404/502/403/429/解析失败等）。"""

    def __init__(self, url: str, code: int = 0, message: str = ""):
        super().__init__(message or f"下载源不可用：{url}")
        self.url = url
        self.code = code


class _Stall(Exception):
    """读流过慢 / 无数据超时。"""


# ---------------------------------------------------------------------------
# 底层 HTTP
# ---------------------------------------------------------------------------

def _request(url: str, range_header: str = None, method: str = None) -> urllib.request.Request:
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if range_header:
        headers["Range"] = range_header
    return urllib.request.Request(url, headers=headers, method=method)


def _open(url: str, timeout: int, range_header: str = None, method: str = None):
    req = _request(url, range_header, method)
    return urllib.request.urlopen(req, timeout=timeout)


def _probe(url: str, timeout: int) -> tuple:
    """一次 Range GET 探测文件大小与 Range 支持，返回 (size, range_ok)。

    PCL2 不会对每个文件先 HEAD 再 GET；这里同样只发一次 bytes=0-0。
    返回 206 / Content-Range 表示支持分片；返回 200 时关闭连接并按单流下载。
    """
    size = -1
    with _DL_SLOTS:
        try:
            resp = _open(url, timeout, "bytes=0-0")
        except urllib.error.HTTPError as e:
            if e.code in (404, 416, 403, 429, 502):
                raise _SourceDead(url, e.code, f"HTTP {e.code}")
            return size, False
        try:
            cr = resp.headers.get("Content-Range")
            status = getattr(resp, "status", 0)
            range_ok = status == 206 or bool(cr)
            if cr and "/" in cr:
                total = cr.rsplit("/", 1)[1].strip()
                if total.isdigit():
                    size = int(total)
            if size < 0:
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit():
                    size = int(cl)
            return size, range_ok
        finally:
            try:
                resp.close()
            except Exception:
                pass


def _read_all(url: str, timeout: int) -> bytes:
    resp = _open(url, timeout)
    try:
        return resp.read()
    finally:
        resp.close()


# ---------------------------------------------------------------------------
# 单文件下载
# ---------------------------------------------------------------------------

def _part_path(dest: Path, start: int, end: int) -> Path:
    return Path(f"{dest}.part_{start}_{end}")


def _plan_chunks(size: int) -> list:
    """PCL 风格切分：单文件最多切成全局线程数那么多段，大文件吃满 64 线程。"""
    if size < SPLIT_MIN or size <= 0:
        return [(0, max(0, size - 1))]
    n = max(1, min(DOWNLOAD_THREADS, (size + RANGE_CHUNK_MIN - 1) // RANGE_CHUNK_MIN))
    chunk = (size + n - 1) // n
    chunks = []
    for i in range(n):
        start = i * chunk
        if start >= size:
            break
        end = min(size - 1, start + chunk - 1)
        chunks.append((start, end))
    return chunks


def _download_stream(src: str, dest: Path, on_bytes, timeout: int) -> Path:
    with _DL_SLOTS:
        return _download_stream_unlocked(src, dest, on_bytes, timeout)


def _download_stream_unlocked(src: str, dest: Path, on_bytes, timeout: int) -> Path:
    """单线程整文件流式下载到 dest（临时文件 + 原子替换）。"""
    tmp = dest.with_suffix(dest.suffix + ".stream")
    last_recv = time.monotonic()
    resp = _open(src, timeout)
    try:
        with open(tmp, "wb") as f:
            while True:
                try:
                    block = resp.read(READ_BUF)
                except (TimeoutError, urllib.error.URLError, OSError) as e:
                    raise _Stall(str(e))
                if not block:
                    break
                f.write(block)
                last_recv = time.monotonic()
                if on_bytes is not None:
                    try:
                        on_bytes(len(block))
                    except Exception:
                        pass
                if time.monotonic() - last_recv > STALL_SECONDS:
                    raise _Stall("读流过慢，断开重连")
        os.replace(tmp, dest)
    finally:
        resp.close()
        if tmp.exists():
            try:
                tmp.unlink()
            except Exception:
                pass
    return dest


def _download_chunk(src: str, start: int, end: int, part: Path,
                   on_bytes, timeout: int) -> int:
    with _DL_SLOTS:
        return _download_chunk_unlocked(src, start, end, part, on_bytes, timeout)


def _download_chunk_unlocked(src: str, start: int, end: int, part: Path,
                             on_bytes, timeout: int) -> int:
    # 断点续传：分片已完整则直接复用
    if part.exists() and part.stat().st_size == end - start + 1:
        if on_bytes is not None:
            try:
                on_bytes(part.stat().st_size)
            except Exception:
                pass
        return part.stat().st_size

    written = 0
    last_recv = time.monotonic()
    tmp = None
    resp = _open(src, timeout, f"bytes={start}-{end}")
    try:
        status = resp.status
        cr = resp.headers.get("Content-Range")
        range_ok = status == 206 or bool(cr)
        if not range_ok:
            # 源忽略了 Range：交给上层退回单线程整文件下载
            resp.close()
            raise _SourceDead(src, status, "源不支持分段下载")

        tmp = part.with_suffix(part.suffix + ".writing")
        with open(tmp, "wb") as f:
            while True:
                try:
                    block = resp.read(READ_BUF)
                except (TimeoutError, urllib.error.URLError, OSError) as e:
                    raise _Stall(str(e))
                if not block:
                    break
                f.write(block)
                written += len(block)
                last_recv = time.monotonic()
                if on_bytes is not None:
                    try:
                        on_bytes(len(block))
                    except Exception:
                        pass
                if time.monotonic() - last_recv > STALL_SECONDS:
                    raise _Stall("读流过慢，断开重连")
        os.replace(tmp, part)
        return written
    finally:
        resp.close()
        if tmp is not None and tmp.exists():
            try:
                tmp.unlink()
            except Exception:
                pass


def _merge_parts(dest: Path, chunks: list) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        try:
            dest.unlink()
        except Exception:
            pass
    with open(dest, "wb") as out:
        for start, end in chunks:
            part = _part_path(dest, start, end)
            if not part.exists():
                raise RuntimeError(f"分片缺失：{part.name}")
            with open(part, "rb") as f:
                shutil.copyfileobj(f, out, length=1024 * 1024)
    for start, end in chunks:
        part = _part_path(dest, start, end)
        try:
            part.unlink()
        except Exception:
            pass


def _cleanup_parts(dest: Path) -> None:
    parent = dest.parent
    if not parent.exists():
        return
    for p in parent.glob(f"{dest.name}.part_*"):
        try:
            p.unlink()
        except Exception:
            pass


def _download_from_source(src: str, dest: Path, size: int, sha1: str,
                          on_bytes, timeout: int) -> Path:
    # 小文件不需要 Range 探测：直接一条 GET 流式下载，省掉 PCL2 也不会做的
    # HEAD + Range 双请求。大文件或大小未知时才探测一次，便于并发分片。
    range_ok = False
    if size is None or size <= 0 or size >= SPLIT_MIN:
        probe_size, range_ok = _probe(src, timeout)
        if probe_size >= 0:
            size = probe_size

    split = size >= SPLIT_MIN and range_ok and size > 0
    if not split:
        # 单线程整文件流式下载（含大小未知 / 源不支持 Range 的情况）
        _download_stream(src, dest, on_bytes, timeout)
    else:
        chunks = _plan_chunks(size)
        futures = {
            _RANGE_POOL.submit(_download_chunk, src, start, end,
                               _part_path(dest, start, end), on_bytes, timeout): (start, end)
            for start, end in chunks
        }
        errors = []
        for fut in futures:
            try:
                fut.result()
            except Exception as e:  # noqa: BLE001
                errors.append(e)
        if errors:
            raise errors[0]
        _merge_parts(dest, chunks)

    # 合并后校验
    if size >= 0 and dest.stat().st_size != size:
        raise RuntimeError(
            f"文件大小不一致：期望 {size}，实际 {dest.stat().st_size}")
    if sha1:
        if sha1_of(dest).lower() != sha1.lower():
            raise RuntimeError("SHA1 校验不通过")
        _mark_verified(dest, sha1, dest.stat().st_size)
    return dest


def _free_space(path: Path) -> int:
    try:
        return shutil.disk_usage(path).free
    except Exception:
        return 10 ** 12


def download_file(url: str, dest, size=None, use_mirror: bool = True,
                  timeout: int = 40, sha1: str = None, on_bytes=None) -> Path:
    """下载单个文件。已存在时按大小 + SHA1 判断是否需要重下。

    多源回退：坏源拉黑，整文件最多自动重试一次；分片 .part 支持续传。
    on_bytes(新增字节数) 用于统计实时下载速度。
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    # 已有文件校验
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
            try:
                dest.unlink()
            except Exception:
                pass

    # 磁盘空间预检
    if size and size > 0:
        free = _free_space(dest.parent)
        if free < size + DISK_HEADROOM:
            raise RuntimeError(
                f"磁盘空间不足：需要约 {human_size(size)}，剩余 {human_size(free)}")

    candidates = _candidates(url, use_mirror)
    disabled = set()
    retried = False
    last_err = None

    while True:
        active = [u for u in candidates if u not in disabled]
        if not active:
            break
        err = None
        for src in active:
            try:
                return _download_from_source(src, dest, size or -1, sha1,
                                             on_bytes, timeout)
            except _SourceDead as e:
                disabled.add(src)
                err = e
            except (_Stall, OSError, urllib.error.URLError, RuntimeError) as e:
                # 分片损坏 / 慢断：换源；若全部源都失败则走整体重试
                err = e
            last_err = err
        # 当前轮所有源都失败：整体重试一次，清空坏源记录
        if not retried:
            retried = True
            disabled.clear()
            time.sleep(0.4)
            continue
        break

    _flush_cache()
    if last_err is not None:
        raise RuntimeError(f"下载失败：{Path(url).name} ({last_err})")
    raise RuntimeError(f"下载失败：{Path(url).name}")


def download_file_progress(url: str, dest, size=None, use_mirror: bool = True,
                           timeout: int = 40, sha1: str = None,
                           on_progress=None, label: str = "") -> Path:
    """单文件下载，并把字节流速 / 百分比转换成下载管理卡片可用的进度文字。"""
    prog = on_progress or (lambda *_a: None)
    dest = Path(dest)
    total = int(size or 0)
    name = label or f"下载 {dest.name}"
    got = 0
    started = time.monotonic()
    last_report = 0.0
    prog(0.0, name)

    def on_bytes(n):
        nonlocal got, last_report
        got += int(n or 0)
        now = time.monotonic()
        if now - last_report < 0.18:
            return
        last_report = now
        speed = got / max(0.05, now - started)
        pct = min(0.99, got / total) if total > 0 else 0.5
        prog(pct, f"{speed / 1048576:.1f} MB/s · {name}")

    download_file(url, dest, size, use_mirror=use_mirror, timeout=timeout,
                  sha1=sha1, on_bytes=on_bytes)
    prog(1.0, "下载完成")
    return dest


# ---------------------------------------------------------------------------
# 批量并发下载
# ---------------------------------------------------------------------------

def download_many(tasks, on_progress=None, on_log=None, cancel=None,
                  use_mirror: bool = True, workers: int = DOWNLOAD_THREADS) -> int:
    """并发下载。tasks: [{url, path, size, sha1}]；返回失败数量。

    使用 PCL 风格的全局下载池：小文件由 64 个文件线程并发流式下载，大文件
    再交给全局 64 槽的 Range 池分片。workers 参数保留兼容，不再把并发限制在
    8 或 10；真实的并发由 DOWNLOAD_THREADS 控制。
    进度文字带实时速度（MB/s），按 4 次/秒 限流，避免上千文件淹掉主线程。
    """
    total_bytes = sum((t.get("size") or 0) for t in tasks)
    total_count = len(tasks)
    state = {"done_bytes": 0, "done_count": 0}
    lock = threading.Lock()
    samples = deque()
    stop = threading.Event()
    last_emit = [0.0]

    def _speed():
        now = time.monotonic()
        while samples and now - samples[0][0] > 3.0:
            samples.popleft()
        if len(samples) < 2:
            return 0.0
        dt = samples[-1][0] - samples[0][0]
        if dt <= 0.05:
            return 0.0
        return max(0.0, (samples[-1][1] - samples[0][1]) / dt)

    def emit(force=False):
        if on_progress is None:
            return
        with lock:
            now = time.monotonic()
            if not force and now - last_emit[0] < 0.25:
                return
            last_emit[0] = now
            db, dc = state["done_bytes"], state["done_count"]
            sp = _speed()
        if total_bytes > 0:
            pct = min(1.0, db / total_bytes)
        else:
            pct = dc / max(1, total_count)
        txt = f"{dc}/{total_count} 个文件"
        if sp > 0:
            txt = f"{sp / 1048576:.1f} MB/s · {txt}"
        else:
            txt = f"等待响应 · {txt}"
        try:
            on_progress(pct, txt)
        except Exception:
            pass

    def add_bytes(n):
        with lock:
            state["done_bytes"] += n
            samples.append((time.monotonic(), state["done_bytes"]))
            while len(samples) > 600:
                samples.popleft()
        emit()

    def work(t):
        if stop.is_set():
            return
        try:
            download_file(t["url"], t["path"], t.get("size"),
                          use_mirror=use_mirror, sha1=t.get("sha1"),
                          on_bytes=add_bytes)
        except Exception as e:  # noqa: BLE001
            with lock:
                failed.append((t, str(e)))
                n_failed = len(failed)
            if n_failed >= 12:
                stop.set()
            if on_log:
                try:
                    on_log(f"[失败] {Path(t['path']).name}: {e}")
                except Exception:
                    pass
            return
        with lock:
            state["done_count"] += 1
        emit()

    failed = []
    if on_log:
        on_log(f"开始下载 {total_count} 个文件…")
    emit(force=True)
    # 全局文件池：不再为每个 download_many 调用临时创建 8/10 个线程
    futures = [_FILE_POOL.submit(work, t) for t in tasks]
    for fut in futures:
        try:
            fut.result()
        except Exception:
            pass
    _flush_cache()
    emit(force=True)

    if failed:
        for t, err in failed[:4]:
            if on_log:
                on_log(f"[失败] {Path(t['path']).name}: {err}")
        raise RuntimeError(f"有 {len(failed)} 个文件下载失败，请重试或切换下载源")
    return 0


# ---------------------------------------------------------------------------
# 元数据请求（带分级重试，对齐 PCL2 NetRequestByClientRetry）
# ---------------------------------------------------------------------------

def http_get(url: str, timeout: int = 30, use_mirror: bool = True,
             retries: int = 2) -> bytes:
    """获取字节内容，镜像失败自动回退官方源。

    重试节奏：首轮 → 歇 0.5s → 次轮；429 睡 10s；403/404 不重试直接抛。
    """
    candidates = _candidates(url, use_mirror)
    last_err = None
    delays = [0, 0.5, 0.5]

    for attempt in range(retries + 1):
        for u in candidates:
            try:
                return _read_all(u, timeout)
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code in (403, 404):
                    raise RuntimeError(f"请求失败：HTTP {e.code}：{u}")
                if e.code == 429:
                    time.sleep(10)
            except Exception as e:  # noqa: BLE001
                last_err = e
        if attempt < retries:
            time.sleep(delays[min(attempt, len(delays) - 1)])
    raise RuntimeError(f"网络请求失败：{url}\n{last_err}")


def get_json(url: str, timeout: int = 30, use_mirror: bool = True) -> dict:
    return json.loads(http_get(url, timeout=timeout, use_mirror=use_mirror).decode("utf-8"))


def ping(url: str, timeout: int = 6) -> int:
    """测直连延迟（毫秒），失败返回 -1。"""
    start = time.monotonic()
    try:
        req = _request(url)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp.read(64)
        return int((time.monotonic() - start) * 1000)
    except Exception:
        return -1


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
