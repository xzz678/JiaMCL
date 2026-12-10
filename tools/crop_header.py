import sys

from PySide6.QtGui import QImage, QGuiApplication

app = QGuiApplication(sys.argv)
img = QImage(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\shot_real.png")
print(img.width(), img.height())
crop = img.copy(300, 60, 1160, 100).scaled(2320, 200)
crop.save(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\crop_header.png")
print("ok")
