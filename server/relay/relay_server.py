"""
JiaMCL 自建联机中继（纯 Python 标准库，纯 TCP 行协议，可常驻 Windows Server）。

适配“只能单端口映射、无直连公网 IP”的 VPS：不用动态端口池，改用固定槽位。
每个监听端口在面板里各加一条 内网→外网 映射；后端按映射表对外公布外网地址。

端口（内网监听 / 面板映射后的外网端口）
--------------------------------------
signal_port   信令：开房注册、输码查询、心跳、通知
channel_port  数据通道：每个访客会话一条新连接
slots         访客入口槽位列表，每个槽位一条映射；几个槽位就能同时开几个房间

消息协议（每条消息一行 JSON，\\n 结尾；配对后裸字节直通）
------------------------------------------------------
开房者（host）
  1. 连 signal，发: {"type":"host","secret":"...","name":"...","mc_port":25565}
  2. 后端回: {"type":"host_ok","code":"J/...","host":"...","channel_port":N,
               "data_port":N,"token":"..."}   （端口均为对外公布的外网端口）
  3. 有访客时下发: {"type":"conn","session":"<sid>"}
  4. 心跳: {"type":"ping"} -> {"type":"pong"}

加入者（joiner）
  连 signal，发: {"type":"join","code":"J/..."}
  -> {"type":"join_ok","host":"...","data_port":N"} 或 {"type":"join_err","error":"..."}，随即关闭。

数据通道
  开房者收到 conn 后新开一条到 channel 的连接，发:
  {"type":"data","code":"...","token":"...","session":"<sid>"} 配对后直通。

鉴权: 全局 secret 校验注册；每房间另发 token，data 消息都要带。
"""
from __future__ import annotations

import argparse
import json
import secrets
import socket
import threading
import time
import uuid
from pathlib import Path

# 去掉易混淆字符 I、O、0、1、9（base32 去混淆集）
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ234567"


def gen_code() -> str:
    groups = ["".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3)]
    return "J/" + "-".join(groups)


def _read_line(sock: socket.socket) -> bytes:
    buf = b""
    while b"\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            return b""
        buf += chunk
    line, _, _ = buf.partition(b"\n")
    return line


def _send_json(sock: socket.socket, msg: dict) -> None:
    try:
        sock.sendall((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
    except OSError:
        pass


def pipe_bytes(a: socket.socket, b: socket.socket) -> None:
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


class Relay:
    def __init__(self, secret: str, public_host: str, channel_port: int,
                 slots: list[int], ext_map: dict[int, int], timeout: int = 60):
        self.lock = threading.Lock()
        self.secret = secret
        self.public_host = public_host
        self.channel_port = channel_port
        self.slots = list(slots)
        # 内网端口 -> 面板映射后的外网端口；缺省就用内网端口
        self.ext_map = {int(k): int(v) for k, v in ext_map.items()}
        self.timeout = timeout
        self.rooms: dict[str, dict] = {}
        self.pending: dict[str, socket.socket] = {}
        self._slot_busy: dict[int, bool] = {i: False for i in range(len(self.slots))}

    def _ext(self, internal_port: int) -> int:
        return self.ext_map.get(internal_port, internal_port)

    # ---------- 房间 ----------
    def create_room(self, name: str, mc_port: int) -> dict:
        free = [i for i, busy in self._slot_busy.items() if not busy]
        if not free:
            raise RuntimeError(f"房间已满（最多同时 {len(self.slots)} 个）")
        idx = free[0]
        internal = self.slots[idx]
        pub = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        pub.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        pub.bind(("0.0.0.0", internal))
        pub.listen(16)
        room = {
            "token": secrets.token_urlsafe(24),
            "name": name,
            "mc_port": mc_port,
            "slot_idx": idx,
            "slot_internal": internal,
            "data_port": self._ext(internal),
            "signal_sock": None,
            "last_seen": time.time(),
            "alive": True,
            "pub_sock": pub,
        }
        self._slot_busy[idx] = True
        code = gen_code()
        self.rooms[code] = room
        threading.Thread(target=self._serve_pub, args=(code, room), daemon=True).start()
        return {"code": code, "room": room}

    def lookup(self, code: str) -> dict | None:
        with self.lock:
            room = self.rooms.get(code)
            if not room or not room["alive"] or room["signal_sock"] is None:
                return None
            return {"host": self.public_host, "data_port": room["data_port"]}

    def _serve_pub(self, code: str, room: dict) -> None:
        pub = room["pub_sock"]
        while room["alive"]:
            try:
                client, _ = pub.accept()
            except OSError:
                break
            sid = uuid.uuid4().hex[:12]
            with self.lock:
                self.pending[sid] = client
            _send_json(room.get("signal_sock"), {"type": "conn", "session": sid})

    # ---------- 信令/控制连接 ----------
    def handle_signal(self, sock: socket.socket) -> None:
        code = ""
        try:
            line = _read_line(sock)
            if not line:
                return
            msg = json.loads(line.decode("utf-8"))
            mtype = msg.get("type")

            if mtype == "host":
                if msg.get("secret") != self.secret:
                    _send_json(sock, {"type": "host_err", "error": "secret 无效"})
                    return
                try:
                    out = self.create_room(str(msg.get("name", "朋友")),
                                           int(msg.get("mc_port", 25565)))
                except RuntimeError as e:
                    _send_json(sock, {"type": "host_err", "error": str(e)})
                    return
                code = out["code"]
                room = out["room"]
                with self.lock:
                    room["signal_sock"] = sock
                _send_json(sock, {
                    "type": "host_ok", "code": code, "host": self.public_host,
                    "channel_port": self._ext(self.channel_port),
                    "data_port": room["data_port"], "token": room["token"],
                })
                self._control_loop(sock, code)

            elif mtype == "join":
                info = self.lookup(msg.get("code", ""))
                if info:
                    _send_json(sock, {"type": "join_ok", **info})
                else:
                    _send_json(sock, {"type": "join_err", "error": "房间不存在或已离线"})
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        finally:
            self._detach(code)
            try:
                sock.close()
            except OSError:
                pass

    def _control_loop(self, sock: socket.socket, code: str) -> None:
        while True:
            try:
                line = _read_line(sock)
            except OSError:
                break
            if not line:
                break
            try:
                msg = json.loads(line.decode("utf-8"))
            except json.JSONDecodeError:
                continue
            if msg.get("type") == "ping":
                with self.lock:
                    room = self.rooms.get(code)
                    if not room:
                        break
                    room["last_seen"] = time.time()
                _send_json(sock, {"type": "pong"})

    # ---------- 数据通道 ----------
    def handle_data_channel(self, sock: socket.socket) -> None:
        try:
            line = _read_line(sock)
            if not line:
                sock.close()
                return
            msg = json.loads(line.decode("utf-8"))
            code = msg.get("code", "")
            token = msg.get("token", "")
            sid = msg.get("session", "")
            with self.lock:
                room = self.rooms.get(code)
                if not room or room["token"] != token:
                    sock.close()
                    return
                client = self.pending.pop(sid, None)
            if client is None:
                sock.close()
                return
            pipe_bytes(client, sock)
        except (OSError, ValueError, json.JSONDecodeError):
            try:
                sock.close()
            except OSError:
                pass

    def _detach(self, code: str) -> None:
        if not code:
            return
        with self.lock:
            room = self.rooms.get(code)
            if room:
                room["signal_sock"] = None

    # ---------- 超时回收 ----------
    def reap(self) -> None:
        while True:
            time.sleep(10)
            now = time.time()
            stale = []
            with self.lock:
                for code, room in self.rooms.items():
                    if now - room["last_seen"] > self.timeout:
                        stale.append(code)
                for code in stale:
                    self._close_room(code)

    def _close_room(self, code: str) -> None:
        room = self.rooms.pop(code, None)
        if not room:
            return
        room["alive"] = False
        self._slot_busy[room["slot_idx"]] = False
        for key in ("pub_sock", "signal_sock"):
            s = room.get(key)
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass


def _load_config(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text("utf-8"))
    except Exception:
        return {}


def serve(cfg: dict) -> None:
    secret = cfg["secret"]
    public_host = cfg["public_host"]
    signal_port = int(cfg.get("signal_port", 35170))
    channel_port = int(cfg.get("channel_port", 35172))
    slots = [int(x) for x in cfg.get("slots", [35200, 35201])]
    ext_map = cfg.get("ext_map", {})

    relay = Relay(secret, public_host, channel_port, slots, ext_map)
    threading.Thread(target=relay.reap, daemon=True).start()

    signal = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    signal.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    signal.bind(("0.0.0.0", signal_port))
    signal.listen(32)

    def signal_loop():
        while True:
            sock, _ = signal.accept()
            threading.Thread(target=relay.handle_signal, args=(sock,),
                             daemon=True).start()

    threading.Thread(target=signal_loop, daemon=True).start()

    chan = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    chan.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    chan.bind(("0.0.0.0", channel_port))
    chan.listen(64)

    def chan_loop():
        while True:
            sock, _ = chan.accept()
            threading.Thread(target=relay.handle_data_channel, args=(sock,),
                             daemon=True).start()

    threading.Thread(target=chan_loop, daemon=True).start()

    print(f"[relay] 中继已启动: 信令 :{signal_port}  数据通道 :{channel_port}  "
          f"访客槽位 :{slots}", flush=True)
    while True:
        time.sleep(3600)


def main():
    ap = argparse.ArgumentParser(description="JiaMCL 自建联机中继")
    ap.add_argument("--config", default="relay_config.json", help="配置 JSON 路径")
    ap.add_argument("--secret", help="覆盖配置里的注册密钥")
    ap.add_argument("--public-host", help="覆盖配置里的对外域名/公网IP")
    args = ap.parse_args()

    cfg = _load_config(args.config)
    if args.secret:
        cfg["secret"] = args.secret
    if args.public_host:
        cfg["public_host"] = args.public_host
    if not cfg.get("secret") or not cfg.get("public_host"):
        raise SystemExit("缺少 secret 或 public-host（写进配置文件或用命令行参数传入）")
    serve(cfg)


if __name__ == "__main__":
    main()
