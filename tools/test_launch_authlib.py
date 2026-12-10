import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core.config import cfg
from core import launch

cfg["account"] = {
    "type": "authlib", "name": "TestPlayer", "uuid": "0123456789abcdef0123456789abcdef",
    "access_token": "faketoken", "api_root": "https://littleskin.cn/api/yggdrasil",
    "server": "LittleSkin",
}
cfg["username"] = "TestPlayer"
cfg["memory_mb"] = 2048

versions = sorted(p.name for p in (pathlib.Path(cfg.game_dir) / "versions").glob("*") if p.is_dir())
ver = next((v for v in versions if v in ("26.2", "26.3", "1.21.11")), versions[0] if versions else "")
print("version:", ver)
try:
    cmd, vj = launch.build_command(ver)
except Exception as e:
    print("build failed:", e)
    raise SystemExit(0)
agent = [a for a in cmd if a.startswith("-javaagent:")]
pref = [a for a in cmd if a.startswith("-Dauthlibinjector")]
print("javaagent:", agent[0][:90] if agent else "MISSING")
print("prefetched:", "yes" if pref else "no")
print("userType mojang:", any(a == "mojang" for a in cmd))
print("token in args:", any(a == "faketoken" for a in cmd))
idx = cmd.index("-cp") if "-cp" in cmd else -1
print("mainClass:", cmd[idx + 2] if idx > 0 else cmd[-1][:40])