import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---------------------------------------------------------------- Toast 支持更新文本
p = root / "ui/toast.py"
s = p.read_text("utf-8")
s = s.replace('''    def _fade_out(self):''',
'''    def update_text(self, text=""):
        try:
            if text and hasattr(self, "text_lb"):
                self.text_lb.setText(text)
            self.adjustSize()
            self.setFixedWidth(286)
            self.adjustSize()
        except Exception:
            pass

    def _fade_out(self):''')
p.write_text(s, "utf-8")
print("toast update:", "update_text" in s)

# ---------------------------------------------------------------- MainWindow 进度提示
p = root / "ui/main_window.py"
s = p.read_text("utf-8")
s = s.replace('''        self._toasts = []''', '''        self._toasts = []
        self._progress_toasts = {}''')

s = s.replace('''    def _drop_toast(self, t):''',
'''    def progress_toast(self, key, title, text="0%"):
        """右下角常驻进度提示，同一个 key 复用同一个浮层。"""
        from .toast import Toast
        t = self._progress_toasts.get(key)
        if t is not None:
            t.update_text(text)
            return t
        try:
            t = Toast(self, title, text, seconds=3600)
        except Exception:
            return None
        self._progress_toasts[key] = t
        self._toasts.append(t)
        self._layout_toasts()
        t.show()
        t.raise_()
        return t

    def finish_progress(self, key, text="", seconds=4):
        """把进度浮层转成完成提示，若干秒后消失。"""
        from PySide6.QtCore import QTimer
        t = self._progress_toasts.pop(key, None)
        if t is None:
            self.show_toast("下载完成", text, seconds=seconds)
            return
        t.update_text(text)
        t.show()
        QTimer.singleShot(max(800, int(seconds * 1000)), t._fade_out)

    def _drop_toast(self, t):''')

s = s.replace('''        try:
            self._toasts.remove(t)
        except ValueError:
            pass
        self._layout_toasts()''',
'''        try:
            self._toasts.remove(t)
        except ValueError:
            pass
        for k, v in list(self._progress_toasts.items()):
            if v is t:
                self._progress_toasts.pop(k, None)
        self._layout_toasts()''')
p.write_text(s, "utf-8")
print("main progress:", "progress_toast" in s)

# ---------------------------------------------------------------- ProgressDialog 接进度
p = root / "ui/instance_page.py"
s = p.read_text("utf-8")
s = s.replace('''        job = run_job(work_fn)
        job.signals.log.connect(self._log)''',
'''        self._toast_key = f"progress-{id(self)}"
        try:
            if win is not None:
                win.progress_toast(self._toast_key, title, "准备中…")
        except Exception:
            self._toast_key = ""
        job = run_job(work_fn)
        job.signals.log.connect(self._log)''')

s = s.replace('''    def _progress(self, pct, text=""):
        self.bar.setValue(int(pct))
        if text:
            self.status.setText(text)''',
'''    def _progress(self, pct, text=""):
        self.bar.setValue(int(pct))
        if text:
            self.status.setText(text)
        try:
            if self._toast_key and self.win is not None:
                self.win.progress_toast(self._toast_key, self.windowTitle(),
                                        f"{int(pct)}%  {text}".strip())
        except Exception:
            pass''')

s = s.replace('''        try:
            if self.win is not None:
                self.win.show_toast("下载完成", self.windowTitle()[:60])
        except Exception:
            pass''',
'''        try:
            if self._toast_key and self.win is not None:
                self.win.finish_progress(self._toast_key, "已保存到本地", seconds=4)
            elif self.win is not None:
                self.win.show_toast("下载完成", self.windowTitle()[:60], seconds=4)
        except Exception:
            pass''')
p.write_text(s, "utf-8")
print("progress dialog:", "_toast_key" in s)