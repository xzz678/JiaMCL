import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")))
from PySide6.QtGui import QImage  # noqa: E402

img = QImage(r"C:\Users\zhang\AppData\Local\Temp\skin_test.png").convertToFormat(QImage.Format_ARGB32)
print("fmt alpha?", img.hasAlphaChannel())


def dump(x0, y0, w=8, h=8, title=""):
    print("---", title)
    for y in range(y0, y0 + h):
        row = []
        for x in range(x0, x0 + w):
            c = img.pixelColor(x, y)
            row.append(f"{c.red():02x}{c.green():02x}{c.blue():02x}/{c.alpha():02x}")
        print(" ".join(row))


dump(8, 8, title="face 8,8")
dump(40, 8, title="hat 40,8")