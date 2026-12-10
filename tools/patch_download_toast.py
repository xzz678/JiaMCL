import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py")
s = p.read_text("utf-8")

# ProgressPanel 同步到右下角
old = '''        self.hide()

    def begin(self, title):
        self.title.setText(title)
        self.detail.setText("")
        self.bar.setValue(0)
        self.show()

    def update_progress(self, pct, text=""):
        self.bar.setValue(pct)
        if text:
            self.detail.setText(text)

    def finish(self, text="完成"):
        self.bar.setValue(100)
        self.detail.setText(text)'''
new = '''        self.hide()
        self._win = None
        self._toast_key = ""

    def begin(self, title):
        self.title.setText(title)
        self.detail.setText("")
        self.bar.setValue(0)
        self.show()
        self._toast_key = f"panel-{id(self)}"
        try:
            if self._win is not None:
                self._win.progress_toast(self._toast_key, title, "准备中…")
        except Exception:
            pass

    def update_progress(self, pct, text=""):
        self.bar.setValue(pct)
        if text:
            self.detail.setText(text)
        try:
            if self._win is not None and self._toast_key:
                self._win.progress_toast(self._toast_key, self.title.text(),
                                        f"{int(pct)}%  {text}".strip())
        except Exception:
            pass

    def finish(self, text="完成"):
        self.bar.setValue(100)
        self.detail.setText(text)
        try:
            if self._win is not None and self._toast_key:
                self._win.finish_progress(self._toast_key, text, seconds=4)
                self._toast_key = ""
        except Exception:
            pass'''
assert s.count(old) == 1
s = s.replace(old, new)

# DownloadPage 让 panel 知道主窗口
s = s.replace('''        self.panel = ProgressPanel("安装进度")''',
'''        self.panel = ProgressPanel("安装进度")
        self.panel._win = self.win''')

p.write_text(s, "utf-8")
print("panel toast:", "self.panel._win = self.win" in s)

# ModsPage 安装也走右下角进度
old = '''        btn.setEnabled(False)
        btn.setText("…")
        self.status.setText(f"正在安装 {hit.get('title')}…")'''
new = '''        btn.setEnabled(False)
        btn.setText("…")
        self.status.setText(f"正在安装 {hit.get('title')}…")
        toast_key = f"mod-{hit.get('id')}"
        try:
            self.win.progress_toast(toast_key, hit.get("title") or "下载中", "下载中…")
        except Exception:
            toast_key = ""'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")
            try:
                self.win.show_toast("下载完成",
                                    f"{hit.get('title')} → {Path(str(path)).name}"[:60])
            except Exception:
                pass'''
new = '''        def done(path):
            btn.setText("已安装")
            self.status.setText(f"已保存到 {path}")
            try:
                if toast_key:
                    self.win.finish_progress(
                        toast_key, f"已保存 {Path(str(path)).name}"[:60], seconds=4)
                else:
                    self.win.show_toast("下载完成", Path(str(path)).name[:60])
            except Exception:
                pass'''
assert s.count(old) == 1
s = s.replace(old, new)

old = '''        def failed(msg):
            btn.setEnabled(True)
            btn.setText("重试")
            self.status.setText("安装失败：" + msg.splitlines()[0][:80])'''
new = '''        def failed(msg):
            btn.setEnabled(True)
            btn.setText("重试")
            self.status.setText("安装失败：" + msg.splitlines()[0][:80])
            try:
                if toast_key:
                    self.win.finish_progress(toast_key, "下载失败", seconds=4)
            except Exception:
                pass'''
assert s.count(old) == 1
s = s.replace(old, new)

p.write_text(s, "utf-8")
print("mods toast:", "toast_key" in s)