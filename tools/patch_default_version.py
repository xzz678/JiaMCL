import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/pages.py"
s = p.read_text("utf-8")
old = '''        self.mc_combo.addItems(releases[:80])
        self._loaded_versions = True'''
new = '''        self.mc_combo.addItems(releases[:80])
        try:
            from core import instances
            from core.config import cfg as _cfg
            cur = (instances.current() or {}).get("version") or _cfg.get("last_version") or ""
            if cur and self.mc_combo.findText(cur) >= 0:
                self.mc_combo.setCurrentText(cur)
        except Exception:
            pass
        self._loaded_versions = True'''
print("hit", s.count(old))
p.write_text(s.replace(old, new), "utf-8")

c = root / "core/config.py"
cs = c.read_text("utf-8").replace('VERSION = "1.2.2"', 'VERSION = "1.2.3"')
c.write_text(cs, "utf-8")
m = root / "main.py"
ms = m.read_text("utf-8").replace("JiaMCL.1.2.2", "JiaMCL.1.2.3")
m.write_text(ms, "utf-8")
print("version ok", "1.2.3" in cs)