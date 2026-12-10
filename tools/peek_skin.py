import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

img = QImage(r"C:\Users\zhang\AppData\Local\Temp\skin_test.png")
print("size", img.width(), img.height())
img.convertToFormat(QImage.Format_ARGB32).scaled(
    512, 512, Qt.KeepAspectRatio, Qt.FastTransformation).save(
    r"C:\Users\zhang\AppData\Local\Temp\skin_big.png", "PNG")
from core import skin  # noqa: E402

face = skin.crop_head(img, 256)
print("face", face.width())
face.save(r"C:\Users\zhang\AppData\Local\Temp\face_big.png", "PNG")