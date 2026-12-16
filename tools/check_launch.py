"""检查 Roooooo 整合包的启动命令构造（不真正启动游戏）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import cfg  # noqa: E402
from core import launch as L  # noqa: E402
from pathlib import Path  # noqa: E402

vid = sys.argv[1] if len(sys.argv) > 1 else "Roooooo"
root = Path(cfg.game_dir)
print("游戏根目录:", root)
gdir = L.resolve_game_dir(vid)
print("实际游戏目录:", gdir)

vj = L.resolve_version_json(root, vid)
print("合并后 id:", vj.get("id"), "| mainClass:", vj.get("mainClass"))
print("clientVersion:", vj.get("clientVersion"), "| jar 继承:", vj.get("jar"), "| inheritsFrom(残留):", vj.get("inheritsFrom"))

jar = L.client_jar_path(root, vid)
print("客户端 jar:", jar, "存在:", jar.exists())

cmd, _ = L.build_command(vid, java_exe="java.exe", memory_mb=4096)
cp = None
for i, a in enumerate(cmd):
    if a in ("-cp", "-classpath"):
        cp = cmd[i + 1]
        break
cp = cp or ""
entries = cp.split(os.pathsep)
print("classpath 条目:", len(entries))
miss = [e for e in entries if not e.lower().endswith(".jar") or not Path(e).exists()]
print("不存在的 classpath 条目:", len(miss))
for e in miss[:10]:
    print("  缺:", e)
print("含 fabric-loader:", any("fabric-loader" in e for e in entries))
print("含 fabric-api:", any("fabric-api" in e.replace("\\", "/") for e in entries))

gd_arg = [cmd[i + 1] for i, a in enumerate(cmd) if a == "--gameDir"]
print("--gameDir:", gd_arg)
nat = L.build_command(vid, java_exe="java.exe")[0]
print("natives 目录 dll 数:", len(list((root / "versions" / vid / "natives").glob("*.dll")))
      + len(list((root / "versions" / vid / "natives").glob("*.so"))))
print("jvm 参数里的 natives 子目录残留:",
      [a for a in cmd if "natives" in a.lower() and any(s in a.lower() for s in ("/java", "/jna", "/lwjgl", "/netty"))][:5])
print("参数尾部带空格的:", [a for a in cmd if a != a.strip()][:5])
print("主类:", cmd[-1 - 0] if False else cmd[cmd.index(vj.get("mainClass"))] if vj.get("mainClass") in cmd else "?")
print("总参数数:", len(cmd))
