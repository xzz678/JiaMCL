"""给主窗口加 AI 悬浮按钮。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "main_window.py"
t = p.read_text("utf-8")

anchor = "        # 第一次启动就把目录建出来（默认 C:\\\\JiaMC音乐），用户自己改过的目录优先"
if anchor not in t:
    anchor = "        folder = ensure_music_dir()"

init_block = """
        # 右下角 AI 悬浮按钮（头像图标，可拖动，单击开 AI 页）
        try:
            from .ai_dot import AIDot
            self.ai_dot = AIDot(self)
            self.ai_dot.place_default()
            self.ai_dot.raise_()
        except Exception:
            self.ai_dot = None
"""
if "self.ai_dot = AIDot(self)" not in t:
    t = t.replace(anchor, init_block + "\n" + anchor, 1)

if "        self.ai_dot " not in t:
    t = t.replace("        self._place_music()\n",
                  "        self._place_music()\n"
                  "        if getattr(self, 'ai_dot', None) is not None:\n"
                  "            self.ai_dot.move(self.ai_dot._clamp(self.ai_dot.pos()))\n", 1)

p.write_text(t, "utf-8")
print("ai_dot" in t, t.count("self.ai_dot"))
