"""构造启动命令并拉起游戏进程。"""
import hashlib
import json
import os
import subprocess
import threading as _threading
import threading
import uuid
from pathlib import Path

from . import java as java_mod
from . import meta
from .config import cfg

TOKEN_RE = __import__("re").compile(r"\$\{([^}]+)\}")


def offline_uuid(name: str) -> str:
    digest = hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest()
    return str(uuid.UUID(bytes=digest, version=3))


def _sub(text: str, mapping: dict) -> str:
    def rep(m):
        key = m.group(1)
        return str(mapping.get(key, m.group(0)))
    return TOKEN_RE.sub(rep, text)


def _flatten_args(entries, features=None) -> list:
    out = []
    for entry in entries or []:
        if isinstance(entry, str):
            out.append(entry)
        elif isinstance(entry, dict):
            if meta.is_allowed(entry.get("rules"), features):
                value = entry.get("value")
                if isinstance(value, list):
                    out.extend([v for v in value if isinstance(v, str)])
                elif isinstance(value, str):
                    out.append(value)
    return out


def build_command(version_id: str, java_exe: str = "", memory_mb: int = None) -> list:
    gd = Path(cfg.game_dir)
    vdir = gd / "versions" / version_id
    json_file = vdir / f"{version_id}.json"
    if not json_file.exists():
        raise RuntimeError(f"未安装版本 {version_id}")
    vj = json.loads(json_file.read_text("utf-8"))

    account = cfg.get("account") or {}
    acc_type = (account.get("type") or "").lower()
    is_authlib = acc_type == "authlib" and bool(account.get("access_token"))
    online = bool(account.get("access_token") and account.get("uuid"))
    if online:
        username = account.get("name") or "Player"
        auth_uuid = account.get("uuid")
        access_token = account.get("access_token")
    else:
        username = (cfg.get("username") or "Steve").strip() or "Steve"
        auth_uuid = offline_uuid(username)
        access_token = "0" * 32
    memory_mb = int(memory_mb or cfg.get("memory_mb") or 4096)
    memory_mb = max(1024, min(memory_mb, 65536))

    assets_index = (vj.get("assetIndex") or {}).get("id") or vj.get("assets") or "legacy"
    natives = vdir / "natives"
    natives.mkdir(parents=True, exist_ok=True)

    artifacts, _ = meta.libraries_for(vj)
    classpath_entries = [str(vdir / f"{version_id}.jar")]
    lib_root = gd / "libraries"
    for art in artifacts:
        p = lib_root / art["path"]
        classpath_entries.append(str(p))
    # 去重保序
    classpath = os.pathsep.join(dict.fromkeys(classpath_entries))

    features = {"is_demo_user": False, "has_custom_resolution": False,
                "has_quick_plays_support": False, "is_quick_play_singleplayer": False,
                "is_quick_play_multiplayer": False, "is_quick_play_realms": False}

    width, height = cfg.get("resolution") or [0, 0]
    if width and height:
        features["has_custom_resolution"] = True

    variables = {
        "auth_player_name": username,
        "version_name": version_id,
        "version_type": vj.get("type", "release"),
        "game_directory": str(gd),
        "assets_root": str(gd / "assets"),
        "game_assets": str(gd / "assets" / "virtual" / assets_index),
        "assets_index_name": assets_index,
        "auth_uuid": auth_uuid,
        "auth_access_token": access_token,
        "auth_session": access_token,
        "user_type": "mojang" if is_authlib else ("msa" if online else "legacy"),
        "clientid": "jiamcl",
        "auth_xuid": account.get("xuid", "") if online else "",
        "user_properties": "{}",
        "natives_directory": str(natives),
        "launcher_name": "JiaMCL",
        "launcher_version": "1.2",
        "classpath": classpath,
        "classpath_separator": os.pathsep,
        "library_directory": str(lib_root),
        "resolution_width": str(width or 854),
        "resolution_height": str(height or 480),
    }

    # 日志配置参数
    log_arg = None
    logging_cfg = (vj.get("logging") or {}).get("client") or {}
    if logging_cfg:
        fileinfo = logging_cfg.get("file") or {}
        log_file = gd / "assets" / "log_configs" / (fileinfo.get("id") or "client.xml")
        if log_file.exists():
            log_arg = _sub(logging_cfg.get("argument", ""), {"path": str(log_file)})

    if not java_exe:
        major = (vj.get("javaVersion") or {}).get("majorVersion") or 8
        java_exe = java_mod.find_java(major, cfg.get("java_path", ""))
    if not java_exe:
        raise RuntimeError("没有可用的 Java 运行时，请先在「Java」页面下载")

    args_block = vj.get("arguments")
    jvm_args = []
    game_args = []
    if args_block:
        jvm_args = _flatten_args(args_block.get("jvm"), features)
        game_args = _flatten_args(args_block.get("game"), features)
    else:
        legacy = vj.get("minecraftArguments") or ""
        game_args = legacy.split()

    jvm_args = [_sub(a, variables) for a in jvm_args]
    jvm_args = [a for a in jvm_args if a]

    has_cp = any(a == "-cp" or a == "-classpath" for a in jvm_args)
    cmd = [java_exe]
    cmd.append(f"-Xmx{memory_mb}M")
    cmd.append(f"-Xms{min(memory_mb, 2048)}M")
    cmd.append("-Dfile.encoding=UTF-8")
    cmd.append(f"-Djava.library.path={natives}")
    cmd.append("-Dminecraft.launcher.brand=JiaMCL")
    cmd.append("-Dminecraft.launcher.version=1.2")
    if log_arg:
        cmd.append(log_arg)
    cmd.extend(jvm_args)
    if is_authlib:
        # 外置登录：挂 authlib-injector，让游戏走皮肤站鉴权与皮肤
        from . import authlib
        for a in authlib.javaagent_args(account.get("api_root") or ""):
            cmd.insert(1, a)
    if not has_cp:
        cmd.extend(["-cp", classpath])
    cmd.append(vj.get("mainClass", "net.minecraft.client.main.Main"))
    cmd.extend([_sub(a, variables) for a in game_args])
    return cmd, vj


_CURRENT = {"proc": None}


def current_proc():
    """当前正在运行的游戏进程（没有则 None）。"""
    p = _CURRENT.get("proc")
    if p is not None and p.poll() is not None:
        _CURRENT["proc"] = None
        return None
    return p


def stop_game(force: bool = True) -> bool:
    """一键关闭游戏（含子进程）。返回是否真的杀掉了一个进程。"""
    p = current_proc()
    if p is None:
        return False
    try:
        if os.name == "nt":
            flags = 0x08000000  # CREATE_NO_WINDOW
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                           creationflags=flags, capture_output=True)
        else:
            p.terminate()
        try:
            p.wait(timeout=8)
        except Exception:
            p.kill()
        return True
    except Exception:
        try:
            p.kill()
            return True
        except Exception:
            return False
    finally:
        _CURRENT["proc"] = None


def launch(version_id: str, on_log=None, on_exit=None, memory_mb: int = None):
    log = on_log or (lambda *_: None)
    try:
        account = cfg.get("account") or {}
        if (account.get("type") or "").lower() == "authlib" and account.get("access_token"):
            from . import authlib
            authlib.ensure_valid(account)
        else:
            from . import auth
            if auth.is_logged_in():
                auth.ensure_valid()
    except Exception as e:  # noqa: BLE001
        log(f"[账号] 令牌续期失败，仍使用当前令牌：{e}")
    cmd, vj = build_command(version_id, memory_mb=memory_mb)
    log("启动命令已生成，正在拉起游戏…")
    log("java " + " ".join(cmd[1:4]) + " …")

    env = dict(os.environ)
    env.setdefault("JAVA_TOOL_OPTIONS", "")

    flags = 0
    if os.name == "nt":
        flags = 0x00000200 | 0x08000000  # NEW_PROCESS_GROUP | NO_WINDOW? 保留控制台日志
        flags = 0x00000200

    proc = subprocess.Popen(
        cmd,
        cwd=str(cfg.game_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.PIPE,
        env=env,
        creationflags=flags,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    _CURRENT["proc"] = proc

    def reader():
        try:
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    log(line)
        except Exception:
            pass
        code = proc.wait()
        if _CURRENT.get("proc") is proc:
            _CURRENT["proc"] = None
        if on_exit:
            on_exit(code)

    threading.Thread(target=reader, daemon=True).start()
    return proc