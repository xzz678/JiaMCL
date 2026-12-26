"""PCL-Living-Fork 风格首页的小部件：版本字牌与最近存档卡片。"""
import hashlib

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from .theme import make_icon


def version_tile(name: str, size: int = 68) -> QPixmap:
    """生成 PCL 风格的圆角版本字牌，例如 Roooo → RO 的蓝色方块。"""
    text = "".join(ch for ch in str(name or "") if ch.isalnum())
    initials = (text[:2].upper() if text else "MC")
    seed = int(hashlib.md5(str(name or "mc").encode("utf-8")).hexdigest()[:6], 16)
    palettes = [
        ("#4296E8", "#2B7ACF"), ("#3E8FA2", "#266A7B"),
        ("#5D87D9", "#3B61B4"), ("#C4865C", "#9F6242"),
        ("#7689A8", "#53657E"),
    ]
    c1, c2 = palettes[seed % len(palettes)]
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    r = QRectF(0, 0, size, size)
    path = QPainterPath()
    path.addRoundedRect(r, size * 0.18, size * 0.18)
    p.setClipPath(path)
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0.0, QColor(c1))
    g.setColorAt(1.0, QColor(c2))
    p.fillRect(r, g)
    # 顶部轻微高光，和 PCL-LF 的实例字牌一致
    hi = QLinearGradient(0, 0, 0, size * 0.55)
    hi.setColorAt(0.0, QColor(255, 255, 255, 42))
    hi.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillRect(QRectF(0, 0, size, size * 0.55), hi)
    p.setClipping(False)
    f = QFont()
    f.setPixelSize(int(size * 0.36))
    f.setBold(True)
    p.setFont(f)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(r, Qt.AlignCenter, initials)
    p.end()
    return pm


class RecentWorldCard(QFrame):
    """首页的「继续游玩」卡片：混入世界 icon.png 作模糊背景。"""

    clicked = Signal()
    play_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RecentWorldCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(66)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._save = None
        self._pix = QPixmap()
        self._bg = QPixmap()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(13, 8, 8, 8)
        lay.setSpacing(8)
        tb = QVBoxLayout()
        tb.setSpacing(0)
        tb.addStretch(1)
        self.cont_lb = QLabel("继续游玩")
        self.cont_lb.setStyleSheet("color:rgba(236,242,240,210); font-size:10.5px;")
        self.name_lb = QLabel("")
        self.name_lb.setStyleSheet(
            "color:#F4F7F6; font-size:14px; font-weight:700;")
        self.name_lb.setSizePolicy(self.name_lb.sizePolicy().horizontalPolicy(),
                                   self.name_lb.sizePolicy().verticalPolicy())
        tb.addWidget(self.cont_lb)
        tb.addWidget(self.name_lb)
        tb.addStretch(1)
        lay.addLayout(tb, 1)
        self.play_btn = QPushButton("进入")
        self.play_btn.setIcon(make_icon("play", "#131A19", 10))
        self.play_btn.setCursor(Qt.PointingHandCursor)
        self.play_btn.setFixedHeight(28)
        self.play_btn._keep_light_style = True
        self.play_btn.setStyleSheet(
            "QPushButton{background:#EEF2F1; color:#111817; border:none;"
            " border-radius:12px; padding:0 10px; font-size:11px; font-weight:700;}"
            "QPushButton:hover{background:#FFFFFF;}"
            "QPushButton:pressed{background:#DDE5E3;}")
        self.play_btn.clicked.connect(self.play_clicked.emit)
        lay.addWidget(self.play_btn, 0, Qt.AlignVCenter)
        for lb in (self.cont_lb, self.name_lb):
            lb.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.hide()

    def set_world(self, save):
        self._save = save or None
        if not save:
            self._pix = QPixmap()
            self._bg = QPixmap()
            self.hide()
            return
        self._pix = QPixmap(save.get("icon_path") or "")
        self._bg = QPixmap()
        if not self._pix.isNull():
            # 先缩小再放大，模拟 PCL-LF 的模糊封面背景
            small = self._pix.scaled(44, 16, Qt.IgnoreAspectRatio,
                                     Qt.SmoothTransformation)
            self._bg = small
        self.cont_lb.setText("继续游玩 · " + (save.get("last_played_text") or "最近"))
        self.name_lb.setText(save.get("name") or save.get("folder") or "新的世界")
        self.setToolTip("预览存档：" + (save.get("name") or ""))
        self.show()
        self.update()

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 14, 14)
        p.setClipPath(path)
        p.fillRect(r, QColor("#24302E"))
        if not self._bg.isNull():
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            p.drawPixmap(r.toRect(), self._bg)
        # 左侧和底部压暗，保证文字可读
        g = QLinearGradient(r.left(), 0, r.right(), 0)
        g.setColorAt(0.0, QColor(7, 15, 14, 210))
        g.setColorAt(0.65, QColor(12, 22, 20, 118))
        g.setColorAt(1.0, QColor(10, 16, 15, 180))
        p.fillRect(r, g)
        p.setClipping(False)
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.drawPath(path)
        p.end()
