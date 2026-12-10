from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "music_native.py"
t = p.read_text("utf-8")

t = t.replace(
    "from PySide6.QtGui import QFont, QPainter, QPainterPath, QPixmap",
    "from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap",
    1)

anchor = "def _fmt(ms) -> str:"
helper = '''def heart_icon(color, size=14, filled=True):
    """自绘心形图标，避免 ♥ / ♡ 在个别字体里变豆腐块。"""
    pm = QPixmap(size * 3, size * 3)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(pm.width() / 16.0, pm.height() / 16.0)
    path = QPainterPath()
    path.moveTo(8.0, 14.4)
    path.cubicTo(-1.6, 8.2, 1.4, 1.2, 8.0, 4.9)
    path.cubicTo(14.6, 1.2, 17.6, 8.2, 8.0, 14.4)
    if filled:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
    else:
        p.setPen(QPen(QColor(color), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    p.end()
    pm.setDevicePixelRatio(3)
    return QIcon(pm)


'''
assert anchor in t
t = t.replace(anchor, helper + anchor, 1)

# Row 心形按钮：图标代替字符
old = '''            self.heart.setStyleSheet(
                "QPushButton{border:none; background:transparent; font-size:15px;"
                " color:%s;} QPushButton:hover{color:%s;}"
                % (_theme.MUTED, PRIMARY))'''
new = '''            self.heart.setIconSize(QSize(15, 15))
            self.heart.setStyleSheet(
                "QPushButton{border:none; background:rgba(255,255,255,0.0);"
                " border-radius:13px;} QPushButton:hover{background:rgba(255,255,255,0.75);}")'''
assert old in t
t = t.replace(old, new, 1)

old = '''        liked = self.page.is_liked(self.song)
        self.heart.setText("\\u2665" if liked else "\\u2661")
        self.heart.setToolTip("取消收藏" if liked else "收藏到「我喜欢」")'''
new = '''        liked = self.page.is_liked(self.song)
        self.heart.setIcon(heart_icon(PRIMARY if liked else "#C0C7D2", 14, liked))
        self.heart.setToolTip("取消收藏" if liked else "收藏到「我喜欢」")'''
assert old in t
t = t.replace(old, new, 1)

t = t.replace(
    "from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QSizePolicy, QSlider,",
    "from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QSizePolicy, QSlider,",
    1)

p.write_text(t, "utf-8")
print("heart icon patched")
