import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# 1) 图标裁剪：让手写体 JiaMC 居中
p = root / "tools/make_icon_photo.py"
s = p.read_text("utf-8")
old = '''    # 取中间偏上的方形区域：樱花树 + 太阳 + 字标
    side = min(src.height(), 660)
    box = QRect((src.width() - side) // 2 - 24, 20, side, side)
    box = box.intersected(QRect(0, 0, src.width(), src.height()))
    if box.width() != box.height():
        box = QRect(box.x(), box.y(), min(box.width(), box.height()),
                    min(box.width(), box.height()))
    crop = src.copy(box)'''
new = '''    # 以手写体「JiaMC」的字形中心（约 477, 415）为九宫格中心裁剪，
    # 保证文字在图标里是正的居中，而不是偏右下。
    side = min(src.height(), 660)
    cx, cy = 477, 415
    x0 = max(0, min(src.width() - side, cx - side // 2))
    y0 = max(0, min(src.height() - side, cy - side // 2))
    box = QRect(x0, y0, side, side)
    crop = src.copy(box)'''
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s, "utf-8")
print("icon crop updated")

# 2) 侧栏 logo 文字改回原样（左对齐，不再居中）
p = root / "ui/main_window.py"
s = p.read_text("utf-8")
old = '''        name = QLabel(APP_TITLE)
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet("font-size:17px; font-weight:800; color:#3B2731; letter-spacing:0.5px;")
        sub = QLabel("MINECRAFT LAUNCHER")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("font-size:8px; color:#A6AEBB; letter-spacing:1.2px;")'''
new = '''        name = QLabel(APP_TITLE)
        name.setStyleSheet("font-size:17px; font-weight:800; color:#3B2731; letter-spacing:0.5px;")
        sub = QLabel("MINECRAFT LAUNCHER")
        sub.setStyleSheet("font-size:8px; color:#A6AEBB; letter-spacing:1.2px;")'''
assert s.count(old) == 1
s = s.replace(old, new)
s = s.replace('''        logo_row.addWidget(logo, 0, Qt.AlignVCenter)''',
              '''        logo_row.addWidget(logo)''')
s = s.replace('''        logo_row.setContentsMargins(0, 0, 0, 0)\n''', "")
p.write_text(s, "utf-8")
print("sidebar reverted:", "setAlignment(Qt.AlignCenter)" not in s.split("class MainWindow")[0].split("text_box =")[1][:400])