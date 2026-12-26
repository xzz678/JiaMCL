"""PCL-Living-Fork 风格的页面切换动效。

PCL-LF 用响应 0.46 秒、阻尼 0.86 的页面弹簧：旧页先淡出，新页从 ±22px
处上升并以 0.97 比例放大入场。这里用快照做同样的过渡（只合成位图，不在
动画帧里重排整页控件），保持转场流畅且不影响页面本体的性能。
"""
from PySide6.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QStackedWidget, QWidget

PAGE_RISE = 18.0
PAGE_SCALE = 0.975
PAGE_MS = 280
DETAIL_RISE = 12.0
DETAIL_SCALE = 0.985
DETAIL_MS = 300


class _TransitionOverlay(QWidget):
    def __init__(self, parent, old_pix, new_pix, direction=1, travel=PAGE_RISE,
                 scale=PAGE_SCALE, duration=PAGE_MS):
        super().__init__(parent)
        self._old = old_pix
        self._new = new_pix
        self._dir = 1 if direction >= 0 else -1
        self._travel = float(travel)
        self._scale = float(scale)
        self._t = 0.0
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setGeometry(parent.rect())
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(int(duration))
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._step)
        self._anim.finished.connect(self._finish)
        self.show()
        self.raise_()
        self._anim.start()

    def _step(self, value):
        try:
            self._t = float(value)
        except Exception:
            self._t = 1.0
        self.update()

    def _finish(self):
        self._t = 1.0
        self.update()
        self.hide()
        self.deleteLater()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        if rect.width() <= 1 or rect.height() <= 1:
            p.end()
            return
        # 页面快照自身透明（页面没有铺满底板），先铺统一深色底，避免转场时
        # 交界处露出旧白底或上一页颜色（用户看到的「切换时发白 / 暗块」问题）。
        p.fillRect(rect, QColor("#0B0D11"))
        t = max(0.0, min(1.0, self._t))
        # 旧页：前 70% 淡出，同时轻微向反方向移动/收缩，给新页让位
        old_op = max(0.0, 1.0 - t * 1.35)
        if old_op > 0.01 and not self._old.isNull():
            p.save()
            p.setOpacity(old_op)
            s = 1.0 - 0.012 * t
            p.translate(rect.center().x(), rect.center().y())
            p.scale(s, s)
            p.translate(0.0, -self._travel * 0.35 * t)
            p.drawPixmap(QRectF(-rect.width() / 2, -rect.height() / 2,
                                rect.width(), rect.height()),
                         self._old, QRectF(self._old.rect()))
            p.restore()
        # 新页：从 +travel 处上升到原位，同时 0.975 → 1.0 放大并淡入
        if not self._new.isNull():
            e = 1.0 - (1.0 - t) ** 3
            p.save()
            p.setOpacity(e)
            s = self._scale + (1.0 - self._scale) * e
            p.translate(rect.center().x(), rect.center().y())
            p.scale(s, s)
            p.translate(0.0, self._dir * self._travel * (1.0 - e))
            p.drawPixmap(QRectF(-rect.width() / 2, -rect.height() / 2,
                                rect.width(), rect.height()),
                         self._new, QRectF(self._new.rect()))
            p.restore()
        p.end()


class MotionStack(QStackedWidget):
    """会做 PCL 式快照淡入 / 上滑切换的页面栈。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._overlay = None

    def setCurrentIndex(self, index, old_pix=None):  # noqa: N802
        index = int(index)
        old_index = self.currentIndex()
        if index < 0 or index >= self.count() or index == old_index:
            return
        if not self.isVisible() or self.width() < 40 or self.height() < 40:
            super().setCurrentIndex(index)
            return
        old_widget = self.currentWidget()
        if old_pix is None or old_pix.isNull():
            old_pix = old_widget.grab() if old_widget is not None else QPixmap()
        direction = 1 if index > old_index else -1
        super().setCurrentIndex(index)
        new_widget = self.currentWidget()
        try:
            self.updateGeometry()
            new_widget.ensurePolished()
            new_pix = new_widget.grab()
        except Exception:
            new_pix = QPixmap()
        if old_pix.isNull() or new_pix.isNull():
            return
        self._start_overlay(old_pix, new_pix, direction)

    def setCurrentWidget(self, widget):  # noqa: N802
        idx = self.indexOf(widget)
        if idx >= 0:
            self.setCurrentIndex(idx)

    def _start_overlay(self, old_pix, new_pix, direction):
        old = getattr(self, "_overlay", None)
        if old is not None:
            try:
                old.hide()
                old.deleteLater()
            except Exception:
                pass
        self._overlay = _TransitionOverlay(self, old_pix, new_pix, direction)

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if getattr(self, "_overlay", None) is not None:
            try:
                self._overlay.setGeometry(self.rect())
            except Exception:
                pass
