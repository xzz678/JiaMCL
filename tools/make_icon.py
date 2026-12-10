"""生成启动器图标（粉色渐变 + 樱花）。"""
import os
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QColor, QGuiApplication, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPainterPath, QRadialGradient)

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


def draw(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)

    s = size
    rect = QRectF(0, 0, s, s)
    path = QPainterPath()
    path.addRoundedRect(rect.adjusted(s * 0.02, s * 0.02, -s * 0.02, -s * 0.02),
                        s * 0.24, s * 0.24)
    grad = QLinearGradient(0, 0, s, s)
    grad.setColorAt(0, QColor("#FFA8CE"))
    grad.setColorAt(0.55, QColor("#FF6FA8"))
    grad.setColorAt(1, QColor("#E93C86"))
    p.fillPath(path, grad)

    glow = QRadialGradient(QPointF(s * 0.25, s * 0.12), s * 0.85)
    glow.setColorAt(0, QColor(255, 255, 255, 90))
    glow.setColorAt(1, QColor(255, 255, 255, 0))
    p.fillPath(path, glow)

    # 樱花
    cx, cy = s / 2, s / 2
    p.save()
    p.translate(cx, cy)
    petal = QPainterPath()
    petal.moveTo(0, 0)
    petal.cubicTo(-s * 0.075, -s * 0.13, -s * 0.05, -s * 0.275, 0, -s * 0.285)
    petal.cubicTo(s * 0.05, -s * 0.275, s * 0.075, -s * 0.13, 0, 0)
    p.setPen(Qt.NoPen)
    for i in range(5):
        p.save()
        p.rotate(i * 72)
        p.setBrush(QColor(255, 255, 255, 238))
        p.drawPath(petal)
        p.restore()
    p.setBrush(QColor(255, 236, 244))
    p.drawEllipse(QPointF(0, 0), s * 0.042, s * 0.042)
    for i in range(5):
        p.save()
        p.rotate(i * 72)
        p.setBrush(QColor(255, 168, 200))
        p.drawEllipse(QPointF(0, -s * 0.055), s * 0.013, s * 0.013)
        p.restore()
    p.restore()
    p.end()
    return img


def write_ico(png_path: str, ico_path: str):
    data = open(png_path, "rb").read()
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(data), 22)
    with open(ico_path, "wb") as f:
        f.write(header + entry + data)


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841
    os.makedirs(OUT_DIR, exist_ok=True)
    img = draw(256)
    png = os.path.join(OUT_DIR, "icon.png")
    ico = os.path.join(OUT_DIR, "icon.ico")
    img.save(png, "PNG")
    write_ico(png, ico)
    print("saved", png, ico, os.path.getsize(ico))


if __name__ == "__main__":
    main()