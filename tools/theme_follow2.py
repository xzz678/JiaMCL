import io

ROOT = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL"

p = ROOT + r"\ui\pages.py"
s = io.open(p, encoding="utf-8").read()

anchor = "    def on_launch(self"
assert anchor in s
methods = '''    # ---------- 强调色跟着主题走 ----------
    def _launch_qss(self):
        from PySide6.QtGui import QColor

        from . import theme as _theme

        p = QColor(_theme.PRIMARY)
        return (
            f"QPushButton{{background:{p.name()}; color:#FFFFFF; border-radius:10px;"
            "font-size:14px; font-weight:600; padding:0 26px;}"
            f"QPushButton:hover{{background:{p.lighter(112).name()};}}"
            f"QPushButton:pressed{{background:{QColor(_theme.PRIMARY_DARK).name()};}}"
            f"QPushButton:disabled{{background:{p.lighter(155).name()}; color:#FFFFFF;}}"
        )

    def _kill_qss(self):
        from PySide6.QtGui import QColor

        from . import theme as _theme

        p = QColor(_theme.PRIMARY)
        return (
            f"QPushButton{{background:#FFFFFF; color:{p.name()};"
            f"border:1.5px solid {p.lighter(150).name()};"
            "border-radius:10px; font-size:13.5px; font-weight:600; padding:0 20px;}"
            f"QPushButton:hover{{background:{QColor(_theme.PRIMARY_SOFT).name()};"
            f"border-color:{p.name()};}}"
            f"QPushButton:pressed{{background:{p.lighter(172).name()};}}"
        )

    def _bar_qss(self):
        from PySide6.QtGui import QColor

        from . import theme as _theme

        return ("QProgressBar{background:#EAEDF2; border:none; border-radius:4px;}"
                f"QProgressBar::chunk{{background:{QColor(_theme.PRIMARY).name()};"
                "border-radius:4px;}")

    def retheme(self):
        """主题切换后重新上色（启动按钮、关闭按钮、进度条）。"""
        try:
            self.launch_btn.setStyleSheet(self._launch_qss())
            self.kill_btn.setStyleSheet(self._kill_qss())
            self.bar.setStyleSheet(self._bar_qss())
        except Exception:
            pass

'''
s = s.replace(anchor, methods + anchor, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("home retheme ok")
