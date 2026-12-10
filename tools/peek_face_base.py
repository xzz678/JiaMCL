import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402

src = QImage(r"C:\Users\zhang\AppData\Local\Temp\skin_test.png").convertToFormat(QImage.Format_ARGB32)
base = src.copy(8, 8, 8, 8)
base.scaled(256, 256, Qt.IgnoreAspectRatio, Qt.FastTransformation).save(
    r"C:\Users\zhang\AppData\Local\Temp\face_base_only.png", "PNG")
print("ok")