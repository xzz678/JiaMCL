"""
JiaMCL 自建联机中继客户端（纯 Python 标准库，纯 TCP 行协议）。

- :func:`join` ：输入分享码，向中继查询房间，返回公网进服地址 host:port。
- :class:`RelayHost` ：开房侧。注册房间拿码，维持控制连接；后端通知有访客时，
  新开数据通道并转发到本地 MC 端口（127.0.0.1:mc_port）。

协议与 :mod:`server.relay.relay_server` 对齐，详见后端文件头部说明。
"""
import json
import socket
import threading
import time


class RelayError(Exception):
    pass


def _read_line(sock: socket.socket) -> bytes:
    buf = b""
    while b"\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return b""
        buf += chunk
    line, _, _ = buf.partition(b"\n")
    return line


def _read_reply(sock: socket.socket) -> dict:
    line = _read_line(sock)
    if not line:
        raise RelayError("中继连接已断开")
    try:
        return json.loads(line.decode("utf-8"))
    except json.JSONDecodeError as e:
        raise RelayError("中继返回了无法解析的消息") from e


def join(relay_host: str, signal_port: int, code: str) -> dict:
    """输码查房间，返回 {"ok": True, "address": "host:port"}。失败抛 RelayError。"""
    code = code.strip()
    if not code:
        raise RelayError("先粘贴分享码")
    try:
        sock = socket.create_connection((relay_host, int(signal_port)), timeout=8)
    except OSError as e:
        raise RelayError(f"连不上中继服务器：{e}") from e
    try:
        sock.sendall((json.dumps({"type": "join", "code": code}) + "\n").encode("utf-8"))
        data = _read_reply(sock)
    finally:
        try:
            sock.close()
        except OSError:
            pass
    if data.get("type") != "join_ok":
        raise RelayError(data.get("error") or "房间不存在或已离线")
    host = data.get("host", "")
    port = data.get("data_port")
    if not host or not port:
        raise RelayError("中继返回的地址不完整")
    return {"ok": True, "address": f"{host}:{port}"}


def _pipe(a: socket.socket, b: socket.socket) -> None:
    def forward(x: socket.socket, y: socket.socket) -> None:
        try:
            while True:
                data = x.recv(65536)
                if not data:
                    break
                y.sendall(data)
        except OSError:
            pass
        finally:
            for s in (x, y):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    s.close()
                except OSError:
                    pass

    threading.Thread(target=forward, args=(a, b), daemon=True).start()
    threading.Thread(target=forward, args=(b, a), daemon=True).start()


class RelayHost:
    """开房侧中继隧道。start() 后保持运行，stop() 释放房间。"""

    def __init__(self, relay_host: str, signal_port: int, secret: str,
                 mc_port: int, name: str = ""):
        self.relay_host = relay_host
        self.signal_port = int(signal_port)
        self.secret = secret
        self.mc_port = int(mc_port)
        self.name = name or "朋友的世界"
        self.code = ""
        self.address = ""
        self.host = ""
        self.channel_port = 0
        self.token = ""
        self._running = False
        self._ctrl: socket.socket | None = None
        self._send_lock = threading.Lock()

    # ---------- 生命周期 ----------
    def start(self) -> None:
        try:
            self._ctrl = socket.create_connection(
                (self.relay_host, self.signal_port), timeout=8)
        except OSError as e:
            raise RelayError(f"连不上中继服务器：{e}") from e
        self._send_ctrl({"type": "host", "secret": self.secret,
                         "name": self.name, "mc_port": self.mc_port})
        resp = _read_reply(self._ctrl)
        if resp.get("type") != "host_ok":
            try:
                self._ctrl.close()
            except OSError:
                pass
            raise RelayError(resp.get("error") or "注册房间失败")
        self.code = resp["code"]
        self.host = resp["host"]
        self.channel_port = resp["channel_port"]
        self.token = resp["token"]
        self.address = f"{self.host}:{resp['data_port']}"

        self._running = True
        threading.Thread(target=self._ctrl_loop, daemon=True).start()
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()

    def stop(self) -> None:
        self._running = False
        if self._ctrl is not None:
            try:
                self._ctrl.close()
            except OSError:
                pass
            self._ctrl = None

    # ---------- 内部 ----------
    def _send_ctrl(self, msg: dict) -> None:
        if self._ctrl is None:
            return
        with self._send_lock:
            try:
                self._ctrl.sendall(
                    (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
            except OSError:
                pass

    def _ctrl_loop(self) -> None:
        while self._running:
            try:
                line = _read_line(self._ctrl)
            except OSError:
                break
            if not line:
                break
            try:
                msg = json.loads(line.decode("utf-8"))
            except json.JSONDecodeError:
                continue
            if msg.get("type") == "conn":
                sid = msg.get("session", "")
                threading.Thread(target=self._open_session, args=(sid,),
                                 daemon=True).start()
        self._running = False

    def _heartbeat_loop(self) -> None:
        while self._running:
            for _ in range(15):
                if not self._running:
                    return
                time.sleep(1)
            if self._running:
                self._send_ctrl({"type": "ping"})

    def _open_session(self, sid: str) -> None:
        data_sock = None
        local_sock = None
        try:
            data_sock = socket.create_connection(
                (self.host, self.channel_port), timeout=8)
            data_sock.sendall((json.dumps({
                "type": "data", "code": self.code, "token": self.token,
                "session": sid,
            }) + "\n").encode("utf-8"))
            local_sock = socket.create_connection(
                ("127.0.0.1", self.mc_port), timeout=8)
            _pipe(data_sock, local_sock)
        except OSError:
            for s in (data_sock, local_sock):
                if s is not None:
                    try:
                        s.close()
                    except OSError:
                        pass
