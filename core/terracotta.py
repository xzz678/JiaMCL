"""陶瓦联机（Terracotta）组件与本地帮助进程。

流程对齐 PCL-Living-Fork 的 Terracotta 接入：
- 可选组件：首次启用时从 Gitee / GitHub 下载 PCL 适配的 0.4.2 安装包，
  按固定 SHA-256 校验安装包、主程序与 VCRUNTIME140.DLL。
- 启动 `terracotta-0.4.2-windows-<arch>.exe --hmcl <handshake.json>`，等它写出
  本机 HTTP 端口；通过 `state` / `state/scanning` / `state/guesting` / `state/ide`
  与它通信。联机协议、打洞和端口转发全部由陶瓦上游负责。
"""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

from .config import DATA_DIR

VERSION = "0.4.2"
PROJECT_URL = "https://github.com/burningtnt/Terracotta"
HELP_URL = "https://docs.hmcl.net/multiplayer/help.html"
ATTRIBUTION = "Terracotta | 陶瓦联机 © Burning_TNT 与贡献者"

# EasyTier 官方公共节点 public.easytier.top / public2.easytier.cn 已关停，
# 内置的 etnode.zkitefly.eu.org/node2 也会重定向到无效地址；只靠内置节点经常
# 找不到彼此。用 EasyTier 社区监测站（和 PCL 经典版使用的思路相同）取在线且
# 允许中转的公共节点，通过 API 的 public_nodes 参数与内置节点合并。
NODE_STATUS_URL = "https://info.qtet.cn/uptime/status/easytier"
NODE_HEARTBEAT_URL = "https://info.qtet.cn/uptime/api/status-page/heartbeat/easytier"
# 监测站不可达时的兜底（2026-12-25 当时在线且标注可中转 / 限速中转的节点）
_BUILTIN_PUBLIC_NODES = [
    "tcp://et.sumnight.top:11010",
    "tcp://et-cn-02.kivotos.online:11010",
    "tcp://easytier.weiai.org.cn:11010",
    "tcp://183.230.36.171:11010",
    "tcp://et1.fuis.top:11010",
    "udp://et.basd1.de:11010",
]
_PUBLIC_NODES_CACHE = None
_PUBLIC_NODES_AT = 0.0
_NODES_LOCK = threading.Lock()
_NODES_MAX = 8
_NODES_TTL = 600.0

# 与 PCL-Living-Fork TerracottaComponent.Bundled() 保持一致的固定版本参数
_RELEASES = {
    "x86_64": {
        "size": 8135914,
        "archive": "07EBE139E3CA5F74576E58B1A96EFE59ABDFBE148D3F1A49BFDCA8B6F70745F0",
        "exe": "74C10568A7FEA9C1D38CF8D2D4CA90BAF1517F8E5A26C63D3349DB70BC449796",
        "dll": "475AB98B7722E965BD38C8FA6ED23502309582CCF294FF1061CB290C7988F0D1",
    },
    "arm64": {
        "size": 7211225,
        "archive": "ACFAB0A87A02DEDC6DAB7C05303186C8907F56F815548B693FB3324358DA7D14",
        "exe": "782C2FA911488D487447694ACCA6B17FA68304C87023FB6814B83A167FC2845F",
        "dll": "606CE12F558832EBFD9389DC48C57964AC90EAFAB72721A083E062AFD3688626",
    },
}
_UA = "JiaMCL/%s (Terracotta launcher integration)" % VERSION


def architecture():
    m = (platform.machine() or "").lower()
    if m in ("amd64", "x86_64", "x64"):
        return "x86_64"
    if m in ("arm64", "aarch64"):
        return "arm64"
    return ""


def _info(arch=None):
    arch = arch or architecture()
    return _RELEASES.get(arch)


def supported() -> bool:
    return bool(architecture() and _info())


def _root() -> Path:
    return Path(DATA_DIR) / "terracotta"


def install_dir():
    arch = architecture()
    return _root() / f"{VERSION}-{arch}"


def _exe_name(arch=None):
    return f"terracotta-{VERSION}-windows-{arch or architecture()}.exe"


def _archive_name(arch=None):
    return f"terracotta-{VERSION}-windows-{arch or architecture()}-pkg.tar.gz"


def exe_path():
    return install_dir() / _exe_name()


def dll_path():
    return install_dir() / "VCRUNTIME140.DLL"


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(256 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def component_state() -> str:
    """missing / intact / damaged / unsupported（对齐 PCL 的 TerracottaHealth）。"""
    info = _info()
    if not info:
        return "unsupported"
    exe, dll = exe_path(), dll_path()
    if not exe.is_file() and not dll.is_file():
        return "missing"
    try:
        if (exe.is_file() and dll.is_file() and exe.stat().st_size > 0
                and _sha256_file(exe) == info["exe"]
                and _sha256_file(dll) == info["dll"]):
            return "intact"
    except Exception:
        pass
    return "damaged"


def sources():
    arch = architecture()
    suffix = f"v{VERSION}/{_archive_name(arch)}"
    return [
        "https://gitee.com/burningtnt/Terracotta/releases/download/" + suffix,
        f"{PROJECT_URL}/releases/download/" + suffix,
    ]


def _emit(progress, pct, text=""):
    if progress is None:
        return
    try:
        progress(int(max(0, min(100, pct))), str(text))
    except Exception:
        pass


def _download_archive(progress=None, timeout=40):
    """下载并校验安装包；Gitee 镜像优先，失败换 GitHub。"""
    info = _info()
    if not info or not architecture():
        raise RuntimeError("陶瓦联机只支持 Windows x64 / ARM64。")
    root = _root() / "downloads"
    root.mkdir(parents=True, exist_ok=True)
    target = root / _archive_name()
    errors = []
    for idx, url in enumerate(sources()):
        part = target.with_suffix(target.suffix + ".part")
        try:
            _emit(progress, 2 + idx * 2, "正在连接陶瓦联机下载源…")
            req = urllib.request.Request(url, headers={"User-Agent": _UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                total = int(resp.headers.get("Content-Length") or info["size"])
                got = 0
                with open(part, "wb") as f:
                    while True:
                        chunk = resp.read(64 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        pct = 5 + min(80, got / max(total, 1) * 80)
                        _emit(progress, pct, f"正在下载陶瓦联机组件… {got / 1048576:.1f} MB")
            if part.stat().st_size != info["size"]:
                raise ValueError("大小不符")
            if _sha256_file(part) != info["archive"]:
                raise ValueError("SHA-256 校验失败")
            os.replace(part, target)
            _emit(progress, 86, "安装包校验通过，正在解压…")
            return target
        except Exception as e:  # noqa: BLE001
            errors.append(f"{urllib.parse.urlparse(url).netloc}: {e}")
            try:
                part.unlink()
            except Exception:
                pass
    raise RuntimeError("陶瓦联机组件下载失败：" + "；".join(errors[-2:]))


def _install_archive(archive, progress=None):
    info = _info()
    if not info:
        raise RuntimeError("陶瓦联机只支持 Windows x64 / ARM64。")
    dest = install_dir()
    root = dest.parent
    root.mkdir(parents=True, exist_ok=True)
    stage = root / ("stage-" + uuid.uuid4().hex)
    stage.mkdir(parents=True, exist_ok=False)
    stage_exe = stage / _exe_name()
    stage_dll = stage / "VCRUNTIME140.DLL"
    try:
        _emit(progress, 88, "正在校验并解压陶瓦联机组件…")
        exe_name = _exe_name()
        with tarfile.open(archive, "r:gz") as tf:
            members = {os.path.basename(m.name): m for m in tf.getmembers() if m.isfile()}
            if exe_name not in members or "VCRUNTIME140.DLL" not in members:
                raise RuntimeError("陶瓦联机安装包内容不完整。")
            for member, dest_file in ((members[exe_name], stage_exe),
                                      (members["VCRUNTIME140.DLL"], stage_dll)):
                if member.size > 32 * 1024 * 1024:
                    raise RuntimeError("陶瓦联机安装包文件大小异常。")
                src = tf.extractfile(member)
                if src is None:
                    raise RuntimeError("陶瓦联机安装包无法读取。")
                with open(dest_file, "wb") as out:
                    shutil.copyfileobj(src, out, 256 * 1024)
        if _sha256_file(stage_exe) != info["exe"] or _sha256_file(stage_dll) != info["dll"]:
            raise RuntimeError("陶瓦联机组件的文件 SHA-256 校验失败。")
        dest.mkdir(parents=True, exist_ok=True)
        # exe 最后替换；先替换 DLL，避免正在运行的旧 exe 被替换失败时留下半套新文件
        os.replace(stage_dll, dest / "VCRUNTIME140.DLL")
        os.replace(stage_exe, dest / _exe_name())
        _emit(progress, 98, "陶瓦联机组件安装完成。")
    finally:
        try:
            shutil.rmtree(stage, ignore_errors=True)
        except Exception:
            pass


def ensure_component(progress=None, force=False):
    """确保组件在本机且哈希正确；返回 exe 路径。"""
    if not supported():
        raise RuntimeError("陶瓦联机只支持 Windows x64 / ARM64。")
    if not force:
        _emit(progress, 1, "正在校验陶瓦联机组件…")
        if component_state() == "intact":
            _emit(progress, 100, "陶瓦联机组件已在本机。")
            return exe_path()
    _emit(progress, 2, "准备下载陶瓦联机组件…")
    archive = _download_archive(progress)
    try:
        _install_archive(archive, progress)
    finally:
        try:
            archive.unlink()
        except Exception:
            pass
    if component_state() != "intact":
        raise RuntimeError("陶瓦联机组件安装后校验失败。")
    _emit(progress, 100, "陶瓦联机组件已就绪。")
    return exe_path()


def uninstall_component():
    """删除下载的组件文件（只应在帮助进程已停止后调用）。"""
    d = install_dir()
    if d.exists():
        shutil.rmtree(d, ignore_errors=False)
    return component_state()


def _kill_tree(proc):
    try:
        if proc is None or proc.poll() is not None:
            return
    except Exception:
        return
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=5,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            pass
    try:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=1)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


class TerracottaSession:
    """一个由本启动器管理的陶瓦本地帮助进程（对齐 TerracottaConnection）。"""

    EXPECTED_VERSION = VERSION

    def __init__(self, proc, port):
        self.proc = proc
        self.port = int(port)
        self.base = f"http://127.0.0.1:{self.port}/"
        self.closed = False
        # 不经过系统代理，直连本机回环
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _get(self, route, timeout=4.0):
        req = urllib.request.Request(self.base + route,
                                     headers={"User-Agent": _UA, "Connection": "close"})
        try:
            with self._opener.open(req, timeout=timeout) as resp:
                return resp.read(1024 * 1024).decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 400:
                raise RuntimeError("陶瓦无法接受该房间码，请核对邀请码和当前大厅状态。") from e
            raise RuntimeError(f"陶瓦联机操作失败（HTTP {e.code}）。") from e

    def read_meta(self):
        try:
            d = json.loads(self._get("meta", 3) or "{}")
        except Exception as e:
            raise RuntimeError(f"陶瓦联机接口不可用：{e}") from e
        ver = str(d.get("version") or "").lstrip("v")
        if ver != self.EXPECTED_VERSION:
            raise RuntimeError(f"陶瓦联机组件版本不匹配：{ver or '未知'}")
        return d

    def read_state(self, timeout=4.0):
        text = self._get("state", timeout)
        try:
            d = json.loads(text or "{}")
        except Exception as e:
            raise RuntimeError("陶瓦联机返回了无法解析的状态。") from e
        if not isinstance(d, dict):
            raise RuntimeError("陶瓦联机返回了空状态。")
        return d

    @staticmethod
    def _node_query(nodes):
        parts = []
        for node in nodes or []:
            node = str(node or "").strip()
            if node:
                parts.append("public_nodes=" + urllib.parse.quote(node, safe=""))
        return ("&" + "&".join(parts)) if parts else ""

    def create(self, player="", public_nodes=None):
        params = []
        if player:
            params.append("player=" + urllib.parse.quote(str(player), safe=""))
        for node in public_nodes or []:
            node = str(node or "").strip()
            if node:
                params.append("public_nodes=" + urllib.parse.quote(node, safe=""))
        route = "state/scanning" + (("?" + "&".join(params)) if params else "")
        self._get(route)

    def join(self, code, player="", public_nodes=None):
        code = str(code or "").strip()
        if not code or len(code) > 512:
            raise ValueError("请输入有效的联机房间码。")
        params = ["room=" + urllib.parse.quote(code, safe="")]
        if player:
            params.append("player=" + urllib.parse.quote(str(player), safe=""))
        route = "state/guesting?" + "&".join(params) + self._node_query(public_nodes)
        self._get(route)

    def leave(self):
        self._get("state/ide")

    def read_log(self, timeout=3.0):
        """取陶瓦帮助进程的 application.log 文本（GET /log?fetch=true）。"""
        return self._get("log?fetch=true", timeout=timeout)

    def stop(self):
        if self.closed:
            return
        self.closed = True
        try:
            self._get("panic?peaceful=true", timeout=0.8)
        except Exception:
            pass
        deadline = time.time() + 1.5
        while time.time() < deadline:
            try:
                if self.proc.poll() is not None:
                    break
            except Exception:
                break
            time.sleep(0.05)
        _kill_tree(self.proc)


def start_session(progress=None, timeout=14.0):
    """下载/校验组件并启动帮助进程；返回 TerracottaSession。"""
    exe = ensure_component(progress)
    root = _root()
    runtime = root / "data"
    runtime.mkdir(parents=True, exist_ok=True)
    handshake = runtime / (uuid.uuid4().hex + ".json")
    env = os.environ.copy()
    # 与 PCL 一样隔离 TEMP/TMP，避免和独立运行的陶瓦 / 其他启动器的房间串线
    env["TEMP"] = str(runtime)
    env["TMP"] = str(runtime)
    _emit(progress, 100, "正在启动陶瓦联机组件…")
    try:
        proc = subprocess.Popen(
            [str(exe), "--hmcl", str(handshake)], cwd=str(exe.parent), env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"无法启动陶瓦联机组件：{e}") from e
    session = None
    try:
        deadline = time.time() + timeout
        while not handshake.is_file():
            rc = proc.poll()
            if rc is not None and rc != 0:
                raise RuntimeError(f"陶瓦联机组件启动失败（退出码 {rc}）。")
            if time.time() > deadline:
                raise TimeoutError("等待陶瓦联机启动超时，请重试。")
            time.sleep(0.075)
        try:
            raw = handshake.read_text("utf-8")
            info = json.loads(raw)
            port = int(info.get("port") or 0)
        except Exception as e:
            raise RuntimeError("陶瓦联机没有报告有效的本机接口端口。") from e
        if not (1 <= port <= 65535):
            raise RuntimeError("陶瓦联机没有报告有效的本机接口端口。")
        session = TerracottaSession(proc, port)
        for _ in range(25):
            try:
                session.read_meta()
                return session
            except Exception:
                if proc.poll() is not None:
                    raise RuntimeError("陶瓦联机组件启动后立即退出。")
                time.sleep(0.2)
        raise RuntimeError("陶瓦联机接口未就绪，请重试。")
    except Exception:
        try:
            if session is not None:
                session.stop()
            else:
                _kill_tree(proc)
        except Exception:
            pass
        raise
    finally:
        try:
            handshake.unlink()
        except Exception:
            pass


def _fetch_public_nodes(timeout=6):
    """从 EasyTier 社区监测站取当前在线且可中转的公共节点。"""
    headers = {"User-Agent": _UA, "Accept": "*/*"}
    req = urllib.request.Request(NODE_STATUS_URL, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        html = resp.read(512 * 1024).decode("utf-8", "replace")
    req = urllib.request.Request(NODE_HEARTBEAT_URL, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        hb = json.loads(resp.read(1024 * 1024).decode("utf-8", "replace") or "{}")
    beats = hb.get("heartbeatList") or {}
    found = []
    seen = set()
    pat = re.compile(
        r"\{'id':(\d+),'name':'(.*?)','sendUrl':(\d+),'type':'([^']+)'"
        r"(?:,'url':'([^']*)')?\}")
    for m in pat.finditer(html):
        nid, raw_name, send, typ = int(m.group(1)), m.group(2), int(m.group(3)), m.group(4)
        if send != 0:
            continue
        try:
            name = json.loads('"' + raw_name + '"')
        except Exception:
            name = raw_name
        arr = beats.get(str(nid)) or []
        if not arr:
            continue
        last = arr[-1] if isinstance(arr[-1], dict) else {}
        if last.get("status") != 1:
            continue
        if "禁中转" in name or "*" in name:
            continue
        token = re.split(r"[\s（(]", name.strip(), 1)[0].strip()
        if not re.match(r"^(?:tcp|udp|wss?|quic)://[A-Za-z0-9.\-_:\[\]]+/?$", token):
            continue
        if token.lower() in seen:
            continue
        seen.add(token.lower())
        ping = last.get("ping")
        relay_ok = ("可中转" in name or "限速中转" in name or "中转限速" in name)
        found.append({"url": token, "ping": ping if isinstance(ping, (int, float)) else 99999,
                      "relay": relay_ok, "name": name})
    # 优先可中转，其次延迟；节点名单只用于 public_nodes 参数
    found.sort(key=lambda n: (not n["relay"], n["ping"]))
    return [n["url"] for n in found[:_NODES_MAX]]


def public_nodes(refresh=False, timeout=6):
    """返回要附加到开房 / 加入请求的 public_nodes。

    非 refresh 调用立即返回（有缓存用缓存，没有用今天的在线节点兜底），
    不会卡住创建 / 加入按钮。网络刷新由 maybe_refresh_public_nodes 在后台做。
    """
    global _PUBLIC_NODES_CACHE, _PUBLIC_NODES_AT
    now = time.time()
    with _NODES_LOCK:
        if _PUBLIC_NODES_CACHE and not refresh:
            return list(_PUBLIC_NODES_CACHE)
        if _PUBLIC_NODES_CACHE and now - _PUBLIC_NODES_AT < _NODES_TTL:
            return list(_PUBLIC_NODES_CACHE)
    if not refresh:
        return list(_BUILTIN_PUBLIC_NODES[:_NODES_MAX])
    try:
        nodes = _fetch_public_nodes(timeout=timeout)
    except Exception:
        nodes = []
    with _NODES_LOCK:
        if nodes:
            _PUBLIC_NODES_CACHE = list(nodes)
            _PUBLIC_NODES_AT = time.time()
            return list(nodes)
        if _PUBLIC_NODES_CACHE:
            return list(_PUBLIC_NODES_CACHE)
    return list(_BUILTIN_PUBLIC_NODES[:_NODES_MAX])


def maybe_refresh_public_nodes(timeout=5):
    """在后台线程调用：缓存过期或不存在时刷新在线节点列表。"""
    now = time.time()
    with _NODES_LOCK:
        if _PUBLIC_NODES_CACHE and now - _PUBLIC_NODES_AT < _NODES_TTL:
            return list(_PUBLIC_NODES_CACHE)
    return public_nodes(refresh=True, timeout=timeout)


def check_latest(timeout=8):
    """查询 GitHub 上游最新版本（用于组件更新页展示）。不自动安装未适配版本。"""
    url = "https://api.github.com/repos/burningtnt/Terracotta/releases/latest"
    req = urllib.request.Request(url, headers={
        "User-Agent": _UA, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        d = json.loads(resp.read(2 * 1024 * 1024).decode("utf-8", "replace"))
    tag = str(d.get("tag_name") or "").strip().lstrip("v")
    assets = [a.get("name") for a in (d.get("assets") or []) if a.get("name")]
    def _tuple(v):
        try:
            return tuple(int(x) for x in str(v).split("."))
        except Exception:
            return (0,)
    return {"version": tag or "未知", "url": d.get("html_url") or PROJECT_URL,
            "assets": assets, "newer": _tuple(tag) > _tuple(VERSION)}
