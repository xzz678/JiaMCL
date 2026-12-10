import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")))
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

SRC = r"E:\HugoMoveData\User\zhang\Pictures\落樱池重置.png"
img = QImage(SRC).convertToFormat(QImage.Format_ARGB32)
w, h = img.width(), img.height()
print("size", w, h)

minx, miny, maxx, maxy = w, h, 0, 0
cnt = 0
for y in range(0, h, 2):
    for x in range(0, w, 2):
        c = img.pixelColor(x, y)
        r, g, b = c.red(), c.green(), c.blue()
        # 粉色手写体：亮粉，红明显高于绿
        if r > 195 and b > 150 and (r - g) > 45 and (b - g) > 20:
            cnt += 1
            minx = min(minx, x); maxx = max(maxx, x)
            miny = min(miny, y); maxy = max(maxy, y)
print("bbox", minx, miny, maxx, maxy, "count", cnt, "center", (minx + maxx) // 2, (miny + maxy) // 2)