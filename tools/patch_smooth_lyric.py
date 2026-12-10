import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\immersive.py"
src = io.open(p, encoding="utf-8").read()

old = '''from PySide6.QtCore import QEvent, QRectF, Qt, QTimer'''
new = '''from PySide6.QtCore import (QEasingCurve, QEvent, QPropertyAnimation, QRectF,
                            Qt, QTimer)'''
assert old in src
src = src.replace(old, new)

old = '''        self.lyrics = []
        self._cur_line = -1
        self._dragging = False'''
new = '''        self.lyrics = []
        self._cur_line = -1
        self._dragging = False
        self._anim = None'''
assert old in src
src = src.replace(old, new)

# 平滑滚动
old = '''        self._cur_line = idx
        if 0 <= idx < len(self.ly_labels):
            lb = self.ly_labels[idx]
            lb.setStyleSheet(f"font-size:17px; font-weight:700; color:{PRIMARY};")
            self.scroll.ensureWidgetVisible(lb, 0, 90)'''
new = '''        self._cur_line = idx
        if 0 <= idx < len(self.ly_labels):
            lb = self.ly_labels[idx]
            lb.setStyleSheet(f"font-size:16px; font-weight:700; color:{PRIMARY};")
            self._scroll_to(lb)

    def _scroll_to(self, lb):
        """把当前歌词缓动滚到中间，别一下跳过去。"""
        bar = self.scroll.verticalScrollBar()
        vp = self.scroll.viewport().height()
        target = lb.y() + lb.height() // 2 - vp // 2
        target = max(bar.minimum(), min(bar.maximum(), target))
        if abs(target - bar.value()) <= 2:
            return
        if self._anim is not None:
            self._anim.stop()
        anim = QPropertyAnimation(bar, b"value", self)
        anim.setDuration(420)
        anim.setStartValue(bar.value())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.start()
        self._anim = anim'''
assert old in src
src = src.replace(old, new)

# 普通行字号统一 16，避免高亮时行高变化抖动
src = src.replace('''            lb.setStyleSheet("font-size:15px; color:#7C8AA0;")''',
                  '''            lb.setStyleSheet("font-size:16px; color:#7C8AA0;")''')
src = src.replace('''            self.ly_labels[self._cur_line].setStyleSheet(
                "font-size:15px; color:#7C8AA0;")''',
                  '''            self.ly_labels[self._cur_line].setStyleSheet(
                "font-size:16px; color:#7C8AA0;")''')
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("immersive smooth ok")
