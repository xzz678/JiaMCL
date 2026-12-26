"""PCL 风格全局 UI 动效。

包含：
- MyScrollViewer 同款滚轮平滑滚动：300ms、OutQuint（PCL OutFluent 强缓出），
  每次滚轮按 120px 为基准，支持嵌套滚动区、触控板像素增量与 Shift 横向滚动。
- 所有按钮的按压缩暗回弹（PCL MyButton 按压反馈；已单独安装 add_press_bounce 的不重复）。
- 应用内 QDialog 首次显示时的轻微淡入（PCL 弹出层动效的近似）。
"""
import os

from PySide6.QtCore import (QEvent, QEasingCurve, QObject, QPropertyAnimation,
                            QTimer, QVariantAnimation, Qt)
from PySide6.QtWidgets import (QAbstractButton, QAbstractScrollArea, QDialog,
                               QWidget)

from . import theme as _theme

_SCROLL_MS = 300
_SCROLL_STEP = 120.0


class _MotionFilter(QObject):
    def eventFilter(self, obj, event):  # noqa: N802
        et = event.type()
        if et == QEvent.Wheel:
            try:
                if self._smooth_wheel(obj, event):
                    return True
            except Exception:
                pass
        elif et == QEvent.MouseButtonPress:
            try:
                self._press_bounce(obj)
            except Exception:
                pass
        elif et == QEvent.Show:
            try:
                self._dialog_fade(obj)
            except Exception:
                pass
        return False

    # ------------------------------------------------------------ 滚动
    def _smooth_wheel(self, obj, event):
        if not isinstance(obj, QWidget):
            return False
        if event.modifiers() & Qt.ControlModifier:
            return False
        angle = event.angleDelta()
        pix = event.pixelDelta()
        if pix.isNull():
            dx = angle.x() / 120.0 * _SCROLL_STEP
            dy = angle.y() / 120.0 * _SCROLL_STEP
        else:
            dx, dy = float(pix.x()), float(pix.y())
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            return False
        horizontal = bool(event.modifiers() & Qt.ShiftModifier) or abs(dx) > abs(dy)
        delta = -(dx if horizontal else dy)
        if abs(delta) < 0.01:
            return False
        w = obj
        while w is not None:
            if isinstance(w, QAbstractScrollArea) and not getattr(w, "_jiamcl_no_smooth_scroll", False):
                bar = w.horizontalScrollBar() if horizontal else w.verticalScrollBar()
                if bar is not None and bar.maximum() > bar.minimum():
                    self._animate_scroll(w, bar, delta)
                    event.accept()
                    return True
            w = w.parentWidget()
        return False

    def _animate_scroll(self, area, bar, delta):
        minimum, maximum = bar.minimum(), bar.maximum()
        base = getattr(area, "_smooth_scroll_target", None)
        if base is None:
            base = float(bar.value())
        target = max(float(minimum), min(float(maximum), float(base) + delta))
        old = getattr(area, "_smooth_scroll_anim", None)
        if old is not None:
            area._smooth_scroll_anim = None
            try:
                old.stop()
                old.deleteLater()
            except Exception:
                pass
        area._smooth_scroll_target = target
        if abs(target - float(bar.value())) < 0.5:
            area._smooth_scroll_anim = None
            return
        anim = QVariantAnimation(area)
        anim.setStartValue(float(bar.value()))
        anim.setEndValue(float(target))
        anim.setDuration(_SCROLL_MS)
        try:
            anim.setEasingCurve(getattr(QEasingCurve, "OutQuint", QEasingCurve.OutCubic))
        except Exception:
            anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(
            lambda v, b=bar: b.setValue(int(round(float(v)))))
        anim.finished.connect(lambda a=area, an=anim: self._scroll_done(a, an))
        area._smooth_scroll_anim = anim
        if not getattr(area, "_smooth_scroll_hooked", False):
            area._smooth_scroll_hooked = True
            for b in (area.verticalScrollBar(), area.horizontalScrollBar()):
                try:
                    b.sliderPressed.connect(lambda a=area: self._stop_scroll(a))
                except Exception:
                    pass
        anim.start()

    @staticmethod
    def _scroll_done(area, anim):
        try:
            if getattr(area, "_smooth_scroll_anim", None) is anim:
                area._smooth_scroll_anim = None
                area._smooth_scroll_target = None
        except RuntimeError:
            pass

    @staticmethod
    def _stop_scroll(area):
        try:
            an = getattr(area, "_smooth_scroll_anim", None)
            if an is not None:
                an.stop()
            area._smooth_scroll_anim = None
            area._smooth_scroll_target = None
        except Exception:
            pass

    # ------------------------------------------------------------ 按钮
    @staticmethod
    def _press_bounce(obj):
        if not isinstance(obj, QAbstractButton) or not obj.isEnabled():
            return
        if getattr(obj, "_press_bounce_installed", False):
            # add_press_bounce 已用 pressed 信号处理；全局处理的按钮才在这里回弹
            if getattr(obj, "_press_bounce_global", False):
                _theme.bounce_button(obj)
            return
        obj._press_bounce_installed = True
        obj._press_bounce_global = True
        _theme.bounce_button(obj)

    # ------------------------------------------------------------ 弹窗淡入
    @staticmethod
    def _dialog_fade(obj):
        if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
            return
        if not isinstance(obj, QDialog):
            return
        if not type(obj).__module__.startswith("ui."):
            return
        if getattr(obj, "_jiamcl_dialog_fade_done", False):
            return
        obj._jiamcl_dialog_fade_done = True
        try:
            obj.setWindowOpacity(0.0)
        except Exception:
            return
        QTimer.singleShot(0, lambda d=obj: _MotionFilter._start_dialog_fade(d))

    @staticmethod
    def _start_dialog_fade(dialog):
        try:
            anim = QPropertyAnimation(dialog, b"windowOpacity", dialog)
            anim.setDuration(150)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.start()
            dialog._jiamcl_dialog_fade_anim = anim
        except Exception:
            try:
                dialog.setWindowOpacity(1.0)
            except Exception:
                pass


_INSTALLED = None


def install_motion_fx(app=None):
    """全局只安装一次；返回过滤器对象（没有 QApplication 时返回 None）。"""
    global _INSTALLED
    if _INSTALLED is not None:
        return _INSTALLED
    if app is None:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
    if app is None:
        return None
    _INSTALLED = _MotionFilter(app)
    app.installEventFilter(_INSTALLED)
    return _INSTALLED


def smooth_scroll_to(area, value, duration=_SCROLL_MS):
    """供页内按钮使用的平滑滚动入口（例如返回顶部）。"""
    if area is None:
        return
    bar = area.verticalScrollBar() if isinstance(area, QAbstractScrollArea) else None
    if bar is None:
        return
    area._smooth_scroll_target = float(value)
    anim = QVariantAnimation(area)
    anim.setStartValue(float(bar.value()))
    anim.setEndValue(float(value))
    anim.setDuration(int(duration))
    anim.setEasingCurve(QEasingCurve.OutCubic)
    anim.valueChanged.connect(lambda v: bar.setValue(int(round(float(v)))))
    anim.finished.connect(lambda a=area, an=anim: _MotionFilter._scroll_done(a, an))
    area._smooth_scroll_anim = anim
    anim.start()
