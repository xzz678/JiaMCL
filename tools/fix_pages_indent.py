import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py")
s = p.read_text("utf-8")
old = """            from core import instances
            from core import sysinfo
from core.config import cfg as _cfg"""
new = """            from core import instances
            from core.config import cfg as _cfg"""
print("hit", s.count(old))
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("from core import sysinfo count:", s.count("from core import sysinfo"))
print("top:", s.splitlines()[0:6])