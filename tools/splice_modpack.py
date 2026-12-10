import io, sys, re
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages_extra.py"
n = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\modpack_page_new.py"
src = io.open(p, encoding="utf-8").read()
new = io.open(n, encoding="utf-8").read()
i = src.index("class ModpackPage(QWidget):")
j = src.index("class ContentPage(QWidget):")
src = src[:i] + new + src[j:]
src = src.replace(
    "from PySide6.QtWidgets import (QButtonGroup, QFileDialog, QGridLayout,\n"
    "                               QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)",
    "from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFileDialog, QGridLayout,\n"
    "                               QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)")
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("ok", len(src))
