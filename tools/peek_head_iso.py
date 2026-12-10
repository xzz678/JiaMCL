"""把 6 个面拼成一个立体头部，判断皮肤的脸到底长什么样。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")))

from PySide6.QtGui import QImage, QPainter, QTransform  # noqa: E402

src = QImage(r"C:\Users\zhang\AppData\Local\Temp\skin_test.png").convertToFormat(QImage.Format_ARGB32)
U = 24  # 每个像素放大
x0, y0 = 40, 70
out = QImage(8 * U * 3, 8 * U * 3, QImage.Format_ARGB32)
out.fill(0xFFF6F7F9)


def face(x, y, w=8, h=8):
    return src.copy(x, y, w, h)


p = QPainter(out)
# 顶面（8,0）先画，做菱形压缩
top = face(8, 0)
t = QTransform()
t.shear(0, -0.5)
p.setTransform(QTransform().translate(x0 + 8 * U, y0 + 4 * U).scale(1, 0.6).translate(0, 0))
p.drawImage(0, 0, top.scaled(8 * U, 8 * U))
p.resetTransform()
# 正面（8,8）
p.drawImage(x0, y0 + 4 * U, face(8, 8).scaled(8 * U, 8 * U, aspectMode=1, mode=0))
# 右侧（0,8）
p.drawImage(x0 + 8 * U, y0 + 4 * U, face(0, 8).scaled(8 * U, 8 * U, aspectMode=1, mode=0))
p.end()
out.save(r"C:\Users\zhang\AppData\Local\Temp\head_iso.png", "PNG")
print("saved")