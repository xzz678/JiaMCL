"""构造启动命令并拉起游戏进程。"""
import hashlib
import json
import os
import re
import shutil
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


def _split_user_args(text) -> list:
    """把版本独立设置里的参数文本切成启动参数；支持简单引号。"""
    text = str(text or "").strip()
    if not text:
        return []
    try:
        import shlex
        parts = shlex.split(text, posix=True)
        return [a.strip('"').strip("'") for a in parts
                if a and a not in ('""', "''")]
    except Exception:
        return [a.strip('"').strip("'") for a in text.split()
                if a.strip('"').strip("'")]


def _version_ge(ver, target=(1, 20)) -> bool:
    """判断 MC 版本是否不低于目标（快照按 1.20 前后的周版本估算）。"""
    v = str(ver or "").strip()
    m = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", v)
    if m:
        parts = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
        return parts >= (target[0], target[1], 0)
    m = re.match(r"^(\d{2})w(\d{2})[a-z]$", v, re.I)
    if m:
        year, week = int(m.group(1)), int(m.group(2))
        # 23w14a 起支持 quickPlayMultiplayer（1.20）
        return (year, week) >= (23, 14)
    return False


def _parse_server(text) -> tuple:
    s = str(text or "").strip()
    if not s:
        return "", 0
    if s.startswith("["):
        end = s.find("]")
        if end > 0:
            host = s[1:end]
            rest = s[end + 1:]
            if rest.startswith(":") and rest[1:].isdigit():
                return host, int(rest[1:])
            return host, 25565
    if s.count(":") == 1:
        host, port = s.rsplit(":", 1)
        if port.isdigit():
            return host.strip(), int(port)
    return s, 25565


def _local_version_json(gd: Path, vid: str):
    """读本地 versions/<vid>/<vid>.json，没有就返回 None。"""
    f = gd / "versions" / vid / f"{vid}.json"
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text("utf-8"))
    except Exception:
        return None


def resolve_version_json(gd: Path, vid: str, seen=None) -> dict:
    """读版本 json，并把 inheritsFrom 的父版本合并进来（Forge / NeoForge / 老 Quilt 靠这个）。"""
    seen = list(seen or [])
    if vid in seen:
        return {}
    seen.append(vid)
    vj = _local_version_json(gd, vid)
    if vj is None:
        vj = meta.fetch_version_json(vid, use_mirror=bool(cfg.get("use_mirror", True)))
    vj = dict(vj)
    parent_id = vj.get("inheritsFrom")
    if parent_id:
        parent = resolve_version_json(gd, parent_id, seen)
        if parent:
            vj = meta.merge_version(parent, vj)
        vj.pop("inheritsFrom", None)
    vj["id"] = vid
    return vj


def client_jar_path(gd: Path, vid: str) -> Path:
    """客户端 jar：先找自己的，再按 jar / inheritsFrom 顺着父版本找。"""
    own = gd / "versions" / vid / f"{vid}.jar"
    if own.exists() and own.stat().st_size > 0:
        return own
    vj = _local_version_json(gd, vid) or {}
    jar_id = vj.get("jar") or vj.get("inheritsFrom") or ""
    guard = 0
    while jar_id and guard < 8:
        guard += 1
        p = gd / "versions" / jar_id / f"{jar_id}.jar"
        if p.exists() and p.stat().st_size > 0:
            return p
        pj = _local_version_json(gd, jar_id) or {}
        jar_id = pj.get("jar") or pj.get("inheritsFrom") or ""
    return own


def resolve_game_dir(vid: str) -> Path:
    """版本隔离：交给实例数据层（auto / on / off 三种模式，PCL 式按版本独立）。"""
    try:
        from . import instances
        inst = instances.get(vid)
        if inst:
            return Path(instances.instance_dir(inst))
    except Exception:
        pass
    root = Path(cfg.game_dir)
    vdir = root / "versions" / vid
    for name in ("mods", "saves", "options.txt", "config",
                 "resourcepacks", "shaderpacks"):
        if (vdir / name).exists():
            return vdir
    return root


def _ensure_natives(lib_root: Path, native_arts, dest: Path) -> int:
    """把 natives 压缩包里缺失的 dll/so 解到 dest。

    不再因目录里已有任意 dll 就整体跳过——版本升级后某些原生库可能仍是旧的或缺失，
    只补缺、不覆盖已有的，避免反复解压拖慢启动。
    """
    import zipfile
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    for nat in native_arts or []:
        jar = lib_root / str(nat.get("path") or "")
        if not jar.exists():
            continue
        try:
            with zipfile.ZipFile(jar) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    name = info.filename.replace("\\", "/").split("/")[-1]
                    if not name.lower().endswith((".dll", ".so", ".dylib", ".jnilib")):
                        continue
                    target = dest / name
                    if target.exists() and target.stat().st_size > 0:
                        continue
                    with zf.open(info) as src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    count += 1
        except Exception:
            continue
    return count


def build_command(version_id: str, java_exe: str = "", memory_mb: int = None,
                  game_dir: str = "", quick_world: str = "") -> tuple:
    root = Path(cfg.game_dir)
    vdir = root / "versions" / version_id
    json_file = vdir / f"{version_id}.json"
    if not json_file.exists():
        raise RuntimeError(f"未安装版本 {version_id}")
    inst = {}
    try:
        from . import instances
        inst = instances.get(version_id) or {}
    except Exception:
        inst = {}
    if memory_mb is None:
        try:
            meta_mem = int(inst.get("memory_mb") or 0)
        except Exception:
            meta_mem = 0
        if meta_mem > 0:
            memory_mb = meta_mem
    vj = resolve_version_json(root, version_id)
    if not vj:
        raise RuntimeError(f"版本 {version_id} 信息缺失，请重新安装该版本")
    gdir = Path(game_dir) if game_dir else resolve_game_dir(version_id)
    gdir.mkdir(parents=True, exist_ok=True)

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

    artifacts, native_arts = meta.libraries_for(vj)
    classpath_entries = []
    jar = client_jar_path(root, version_id)
    lib_root = root / "libraries"
    # 先校验原生库压缩包是否存在；缺失的提前报出，避免进游戏后缺 dll/so 直接崩
    missing_natives = []
    for nat in native_arts:
        njar = lib_root / str(nat.get("path") or "")
        if not njar.exists():
            missing_natives.append(str(nat.get("path") or "native"))
    try:
        _ensure_natives(lib_root, native_arts, natives)
    except Exception:
        pass
    missing_libs = list(missing_natives)
    for art in artifacts:
        p = lib_root / art["path"]
        if not p.exists():
            missing_libs.append(art["path"])
        classpath_entries.append(str(p))
    # 客户端 jar 放在类路径末尾（官方启动器顺序），避免与库内同名类冲突
    if jar.exists() and jar.stat().st_size > 0:
        classpath_entries.append(str(jar))
    else:
        missing_libs.append(str(jar))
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
        "game_directory": str(gdir),
        "assets_root": str(root / "assets"),
        "game_assets": str(root / "assets" / "virtual" / assets_index),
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
        log_file = root / "assets" / "log_configs" / (fileinfo.get("id") or "client.xml")
        if log_file.exists():
            log_arg = _sub(logging_cfg.get("argument", ""), {"path": str(log_file)})

    if not java_exe:
        major = (vj.get("javaVersion") or {}).get("majorVersion") or 8
        preferred_java = str(inst.get("java") or "").strip() or cfg.get("java_path", "")
        java_exe = java_mod.find_java(major, preferred_java)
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

    # 版本独立设置：附加 JVM / 游戏参数，以及启动后自动进入服务器
    jvm_args = list(jvm_args or []) + _split_user_args(inst.get("jvm_args"))
    game_args = list(game_args or []) + _split_user_args(inst.get("game_args"))
    server_host, server_port = _parse_server(inst.get("server"))
    if server_host:
        if _version_ge(inst.get("version") or ""):
            game_args.extend(["--quickPlayMultiplayer",
                              f"{server_host}:{server_port}"])
        else:
            game_args.extend(["--server", server_host,
                              "--port", str(server_port)])
    if quick_world and _version_ge(inst.get("version") or ""):
        # 1.20+ 的 quickPlay：启动后直接进入指定存档文件夹
        game_args.extend(["--quickPlaySingleplayer", str(quick_world)])

    jvm_args = [_sub(a, variables).strip() for a in jvm_args]
    # 有些整合包（PCL 生成的 json）把 natives 拆成 natives/java、jna、lwjgl、netty 四个子目录，
    # 我们统一解到 natives 根目录，所以把这些子目录后缀折叠掉
    natives_s = str(natives)
    for suf in ("/java", "/jna", "/lwjgl", "/netty"):
        jvm_args = [a.replace(natives_s + suf, natives_s) for a in jvm_args]
    jvm_args = [a for a in jvm_args if a]

    has_cp = any(a == "-cp" or a == "-classpath" for a in jvm_args)
    cmd = [java_exe]
    cmd.append(f"-Xmx{memory_mb}M")
    cmd.append(f"-Xms{min(memory_mb, 2048)}M")
    # 通用 GC 与稳定性参数：G1GC + 并行引用回收，降低卡顿与崩溃概率
    cmd.append("-XX:+UseG1GC")
    cmd.append("-XX:+ParallelRefProcEnabled")
    cmd.append("-XX:MaxGCPauseMillis=200")
    cmd.append("-XX:+UnlockExperimentalVMOptions")
    cmd.append("-XX:+DisableAttachMechanism")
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

    if missing_libs:
        raise RuntimeError(
            "缺少游戏依赖文件，请重新安装该版本：\n"
            + "\n".join(missing_libs[:12]))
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


def launch(version_id: str, on_log=None, on_exit=None, memory_mb: int = None,
           game_dir: str = "", quick_world: str = ""):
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
    inst = {}
    try:
        from . import instances
        inst = instances.get(version_id) or {}
    except Exception:
        inst = {}
    gdir = Path(game_dir) if game_dir else resolve_game_dir(version_id)
    optimize = cfg.get("memory_optimize")
    if inst.get("memory_optimize") is not None:
        optimize = bool(inst.get("memory_optimize"))
    if optimize:
        try:
            from . import memory as _mem
            # 非管理员时通过 UAC 提权到辅助进程；用户取消则只跳过优化，不阻止启动。
            freed = _mem.optimize_memory(relaunch=True)
            if freed:
                log(f"[内存] 已释放约 {freed} MB 系统缓存")
        except Exception as e:  # noqa: BLE001
            log(f"[内存] 优化跳过：{e}")
    cmd, vj = build_command(version_id, memory_mb=memory_mb, game_dir=str(gdir),
                            quick_world=quick_world)
    log("启动命令已生成，正在拉起游戏…")
    log("[游戏目录] " + str(gdir))
    log("java " + " ".join(cmd[1:4]) + " …")

    env = dict(os.environ)
    env.setdefault("JAVA_TOOL_OPTIONS", "")

    flags = 0
    if os.name == "nt":
        flags = 0x00000200 | 0x08000000  # NEW_PROCESS_GROUP | NO_WINDOW? 保留控制台日志
        flags = 0x00000200

    proc = subprocess.Popen(
        cmd,
        cwd=str(gdir),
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