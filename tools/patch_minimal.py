from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "main_window.py"
t = P.read_text("utf-8")

# 1) 导入（插在 instance_page 导入之后）
old_imp = "from .instance_page import InstancePage\n"
assert old_imp in t
t = t.replace(old_imp, old_imp + "from .minimal import MinimalPage\n", 1)

# 2) 创建 minimal 页
old_stack = '''        for page in (self.home, self.instances, self.download, self.content,
                     self.music_hub, self.online, self.skin, self.settings):
            self.stack.addWidget(page)
'''
new_stack = '''        for page in (self.home, self.instances, self.download, self.content,
                     self.music_hub, self.online, self.skin, self.settings):
            self.stack.addWidget(page)

        # 极简首页（独立深色单屏皮肤，和 stack 共用同一个内容区）
        self._content_box = content
        self._content_lay = cl
        self.minimal = MinimalPage(self)
        cl.addWidget(self.minimal)
        self.minimal.hide()
        self._minimal_on = False
'''
assert old_stack in t
t = t.replace(old_stack, new_stack, 1)

# 3) 启动恢复
old_tail = '''        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))
'''
new_tail = '''        self._updating = False
        self._upd_job = None
        QTimer.singleShot(2000, lambda: self.check_update(silent=True))
        if cfg.get("minimal_home"):
            QTimer.singleShot(0, lambda: self.set_minimal(True))
'''
assert old_tail in t
t = t.replace(old_tail, new_tail, 1)

# 4) set_minimal + goto_page
old_goto = '''    def goto_page(self, index):
        if index < 0 or index >= self.stack.count():
            return
        self.stack.setCurrentIndex(index)'''
new_goto = '''    def set_minimal(self, on=True, persist=False):
        """极简首页开关：隐藏侧栏和常规页面，只留单屏启动页。"""
        on = bool(on)
        self._minimal_on = on
        if persist:
            cfg["minimal_home"] = on
            cfg.save()
        try:
            self.sidebar.setVisible(not on)
            self.stack.setVisible(not on)
            self.minimal.setVisible(on)
            self._content_lay.setContentsMargins(0 if on else 22, 0 if on else 6,
                                                 0 if on else 22, 0 if on else 18)
            if on:
                self.minimal.refresh()
                self.minimal.raise_()
            self._place_music()
        except Exception:
            pass

    def goto_page(self, index):
        if index < 0 or index >= self.stack.count():
            return
        if index == 0 and cfg.get("minimal_home"):
            self.set_minimal(True)
            return
        if getattr(self, "_minimal_on", False):
            self.set_minimal(False)
        self.stack.setCurrentIndex(index)'''
assert old_goto in t
t = t.replace(old_goto, new_goto, 1)
P.write_text(t, "utf-8")
print("main_window patched")

# 5) 配置默认值
C = ROOT / "core" / "config.py"
s = C.read_text("utf-8")
if '"minimal_home"' in s:
    print("config already has key")
else:
    key = "DEFAULTS = {"
    assert key in s
    s = s.replace(key, key + '\n    "minimal_home": False,', 1)
    C.write_text(s, "utf-8")
    print("config default added")
