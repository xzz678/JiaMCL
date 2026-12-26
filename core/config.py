"""全局配置与路径。"""
import json
import os
from pathlib import Path

from .plat import app_support_dir, home_minecraft_dir

APP_NAME = "JiaMCL"
APP_TITLE = "JiaMCL"
VERSION = "1.17.1"

# 内置官方服务端地址：玩家不需要手动填服务器
DEFAULT_SERVER_BASE = "http://m.jiamc.cc:35164/jiamc"


def _appdata() -> Path:
    p = Path(app_support_dir()) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


DATA_DIR = _appdata()
CONFIG_FILE = DATA_DIR / "config.json"
JAVA_DIR = DATA_DIR / "java"
META_DIR = DATA_DIR / "meta"
LOG_DIR = DATA_DIR / "logs"
for _d in (JAVA_DIR, META_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

DEFAULT_GAME_DIR = home_minecraft_dir()

# 兼容旧配置：把 SakuraLauncher 的配置搬过来
_OLD_CONFIG = DATA_DIR.parent / "SakuraLauncher" / "config.json"
if not CONFIG_FILE.exists() and _OLD_CONFIG.exists():
    try:
        CONFIG_FILE.write_text(_OLD_CONFIG.read_text("utf-8"), "utf-8")
    except Exception:
        pass

DEFAULTS = {
    "minimal_home": False,
    "username": "Steve",
    "memory_mb": 4096,
    "game_dir": DEFAULT_GAME_DIR,
    "java_path": "",
    "use_mirror": True,
    "last_version": "",
    "resolution": [0, 0],
    "ms_client_id": "",
    "theme": "sakura",
    "glass": False,
    "glass_blobs": True,
    "download_threads": 64,
    "account": {},
    "music_enabled": False,
    "music_dir": "",
    "memory_optimize": False,
    "music_volume": 70,
    "server_base": DEFAULT_SERVER_BASE,
    "site_account": {},
    "update_skip": "",
    "wallpaper": "",
    "relay_host": "t6.sjcmc.cn",
    "relay_signal_port": 35175,
    "relay_channel_port": 35104,
    "relay_secret": "1234567890",
}


class Config(dict):
    def __init__(self):
        super().__init__(DEFAULTS)
        self.load()

    def load(self):
        try:
            if CONFIG_FILE.exists():
                data = json.loads(CONFIG_FILE.read_text("utf-8"))
                if isinstance(data, dict):
                    for k, v in data.items():
                        self[k] = v
        except Exception:
            pass
        # 旧配置里可能是空值（或玩家清空过），一律回落到内置官方地址
        if not str(self.get("server_base") or "").strip():
            self["server_base"] = DEFAULT_SERVER_BASE

    def save(self):
        try:
            CONFIG_FILE.write_text(
                json.dumps(dict(self), ensure_ascii=False, indent=2), "utf-8"
            )
        except Exception:
            pass

    @property
    def game_dir(self) -> Path:
        p = Path(self.get("game_dir") or DEFAULT_GAME_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


cfg = Config()



