import io, re

p = r"ui\main_window.py"
s = io.open(p, encoding="utf-8").read()

# 1) import
a1 = "from .minimal import MinimalPage"
b1 = "from .minimal import MinimalWindow"
assert a1 in s, "import not found"
s = s.replace(a1, b1)

# 2) construction block
a2 = """        # 极简首页（独立深色单屏皮肤，和 stack 共用同一个内容区）
        self._content_box = content
        self._content_lay = cl
        self.minimal = MinimalPage(self)
        cl.addWidget(self.minimal)
        self.minimal.hide()
        self._minimal_on = False"""
b2 = """        # 极简首页：独立无边框窗口，进入极简时把整个主窗口藏起来（不再叠在主界面上）
        self._content_box = content
        self._content_lay = cl
        self.min_win = None
        self._minimal_on = False"""
assert a2 in s, "ctor block not found"
s = s.replace(a2, b2)

# 3) set_minimal
start = s.index("    def set_minimal(self, on=True, persist=False):")
end = s.index("    def goto_page(self, index):")
old = s[start:end]
new = '''    def set_minimal(self, on=True, persist=False):
        """极简模式：开一个新的无边框极简窗口，然后把主窗口整个藏起来。"""
        on = bool(on)
        if persist:
            cfg["minimal_home"] = on
            cfg.save()
        if on:
            self._open_minimal()
        else:
            self._close_minimal()

    @property
    def minimal(self):
        """兼容旧引用：返回极简页本身（未创建过就是 None）。"""
        return self.min_win.page if self.min_win is not None else None

    def exit_minimal(self):
        self.set_minimal(False)

    def _open_minimal(self):
        if self.min_win is None:
            self.min_win = MinimalWindow(self)
        self._minimal_on = True
        try:
            self.min_win.setGeometry(self.geometry())
            if self.isMaximized():
                self.min_win.showMaximized()
            else:
                self.min_win.show()
            self.min_win.page.refresh()
            # 悬浮按钮跟着搬到极简窗，别留在一个已经藏起来的窗口上
            self._reparent_dots(self.min_win)
            self._place_dots_on(self.min_win)
        except Exception:
            pass
        # 主窗口的流光动画停掉，省得藏在后台还在定时重绘
        try:
            self.blobs.set_active(False)
        except Exception:
            pass
        self.hide()

    def _close_minimal(self):
        self._minimal_on = False
        try:
            if self.min_win is not None:
                self.min_win.hide()
        except Exception:
            pass
        self.show()
        try:
            self.titlebar.setVisible(True)
            self.sidebar.setVisible(True)
            self.stack.setVisible(True)
            self.root.flat = False
            self.root.update()
            if not IS_MAC:
                self._outer.setContentsMargins(14, 14, 14, 14)
            self._content_lay.setContentsMargins(22, 6, 22, 18)
            self._reparent_dots(self)
            self._place_music()
        except Exception:
            pass
        try:
            self.apply_visual_fx()
        except Exception:
            pass
        self.raise_()
        self.activateWindow()

    def _reparent_dots(self, target):
        """音乐浮标 / AI 头像在两个窗口间搬家。"""
        for name in ("music", "ai_dot"):
            d = getattr(self, name, None)
            if d is None:
                continue
            try:
                was = d.isVisible()
                d.setParent(target)
                if was or name == "music":
                    d.show()
                d.raise_()
            except Exception:
                pass

    def _place_dots_on(self, window):
        if window is None:
            return
        for name in ("music", "ai_dot"):
            d = getattr(self, name, None)
            if d is None:
                continue
            try:
                if d.parentWidget() is window:
                    d.move(max(0, window.width() - d.width() - 34),
                           max(0, window.height() - d.height() - 34))
                    d.raise_()
            except Exception:
                pass

'''
s = s[:start] + new + s[end:]

io.open(p, "w", encoding="utf-8").write(s)
print("patched main_window ok")
