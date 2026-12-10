import pathlib

root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# 1) 头像改成正方形（小圆角），字母占位也一样
p = root / "ui/theme.py"
s = p.read_text("utf-8")
old = '''        rect = QRectF(self.rect())
        circle = QPainterPath()
        circle.addEllipse(rect.adjusted(0.5, 0.5, -0.5, -0.5))'''
new = '''        rect = QRectF(self.rect())
        # 正方形头像（只留极小圆角，避免直角太硬）
        r = max(2.0, rect.width() * 0.08)
        circle = QPainterPath()
        circle.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), r, r)'''
assert s.count(old) == 1
s = s.replace(old, new)

old2 = '''            p.setPen(QPen(QColor(PRIMARY_LIGHT), 1.4))
            p.drawEllipse(rect.adjusted(1, 1, -1, -1))'''
new2 = '''            p.setPen(QPen(QColor(PRIMARY_LIGHT), 1.4))
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), r, r)'''
assert s.count(old2) == 1
s = s.replace(old2, new2)

old3 = '''        p.setPen(QPen(QColor(resolve("#F6D6E3")), 1))
        p.drawEllipse(rect.adjusted(0.5, 0.5, -0.5, -0.5))'''
new3 = '''        p.setPen(QPen(QColor(resolve("#F6D6E3")), 1))
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), r, r)'''
assert s.count(old3) == 1
s = s.replace(old3, new3)
p.write_text(s, "utf-8")
print("avatar -> square")

# 2) 侧栏 JiaMCL 字体改粉色
p = root / "ui/main_window.py"
s = p.read_text("utf-8")
old = 'name.setStyleSheet("font-size:17px; font-weight:800; color:#3B2731; letter-spacing:0.5px;")'
new = 'name.setStyleSheet(f"font-size:17px; font-weight:800; color:{PRIMARY}; letter-spacing:0.5px;")'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
if "PRIMARY," not in s.split("class Sidebar")[0]:
    pass
p.write_text(s, "utf-8")
print("sidebar title pink")
print([l for l in s.splitlines() if "from .theme" in l or "import theme" in l][:4])