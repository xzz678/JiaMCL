import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/pages.py"
s = p.read_text("utf-8")

# 定时刷新 CPU / 内存：挂在 refresh 里首次启动
old = '''        self.row_mem.setText(f"{int(cfg.get('memory_mb', 4096)) // 1024} GB")

    def on_launch(self):'''
new = '''        self.row_mem.setText(f"{int(cfg.get('memory_mb', 4096)) // 1024} GB")
        self._update_sysinfo()
        if not getattr(self, "_sys_timer", None):
            self._sys_timer = QTimer(self)
            self._sys_timer.setInterval(2000)
            self._sys_timer.timeout.connect(self._update_sysinfo)
            self._sys_timer.start()

    def _update_sysinfo(self):
        try:
            cpu = sysinfo.cpu_percent()
            mem = sysinfo.memory()
            self.row_cpu.setText(f"{cpu:.0f}%")
            self.row_ram.setText(
                f"{mem['used']:.1f} / {mem['total']:.0f} GB ({mem['percent']:.0f}%)")
        except Exception:
            pass

    def on_launch(self):'''
assert s.count(old) == 1
s = s.replace(old, new)

# ---------------------------------------------------------------- 下载完成提示
old = '''        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")'''
new = '''        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")
            try:
                self.win.show_toast("下载完成",
                                    f"{hit.get('title')} → {Path(str(path)).name}"[:60])
            except Exception:
                pass'''
assert s.count(old) == 1
s = s.replace(old, new)

s = s.replace("import datetime\nimport os",
              "import datetime\nimport os\nfrom pathlib import Path")

p.write_text(s, "utf-8")
print("home sysinfo + toast:", "_update_sysinfo" in s, "show_toast" in s)

# ---------------------------------------------------------------- 详情弹窗 完成提示
p = root / "ui/detail_dialog.py"
s = p.read_text("utf-8")
old = '''            self.status.setText(f"已保存到 {path}")
            if self.on_installed:'''
new = '''            self.status.setText(f"已保存到 {path}")
            try:
                if self.win is not None:
                    self.win.show_toast("下载完成", f"{ver.get('filename') or ver.get('name')}"[:60])
            except Exception:
                pass
            if self.on_installed:'''
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("detail toast:", "show_toast" in s)

# ---------------------------------------------------------------- 进度窗完成提示
p = root / "ui/instance_page.py"
s = p.read_text("utf-8")
old = '''    def _done(self, result):
        self.bar.setValue(100)
        self.status.setText("完成")
        self.close_btn.setText("关闭")
        self._log("✔ 完成")'''
new = '''    def _done(self, result):
        self.bar.setValue(100)
        self.status.setText("完成")
        self.close_btn.setText("关闭")
        self._log("✔ 完成")
        try:
            if self.win is not None:
                self.win.show_toast("下载完成", self.windowTitle()[:60])
        except Exception:
            pass'''
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("progress toast:", "show_toast" in s)