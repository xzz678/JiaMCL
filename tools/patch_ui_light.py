"""把界面从小面积粉渐变改为浅色简约（白卡 + 浅灰描边 + 单一玫红点缀）。

对指定的旧样式片段做精确替换，任何片段缺失会直接报出来，避免静默漏改。
"""
from pathlib import Path

MW = Path("ui/main_window.py")
PG = Path("ui/pages.py")

edits = [
    # ---------------- main_window ----------------
    (MW,
     'from .theme import (BORDER, INK, MUTED, PRIMARY, PRIMARY_DARK, Avatar, Card,\n'
     '                    make_icon, with_shadow)',
     'from .theme import (BORDER, INK, MUTED, PAGE_BG, PRIMARY, PRIMARY_DARK, Avatar,\n'
     '                    Card, make_icon, with_shadow)'),

    (MW,
     '''class Root(QWidget):
    """绘制圆角渐变背景。"""

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(0, 0, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), 20, 20)
        grad = QLinearGradient(0, 0, self.width() * 0.6, self.height())
        grad.setColorAt(0, QColor("#FFFBFD"))
        grad.setColorAt(0.45, QColor("#FFF2F8"))
        grad.setColorAt(1, QColor("#FFE4F0"))
        p.fillPath(path, grad)
        p.setPen(QColor("#FFD2E4"))
        p.drawPath(path)
        p.end()''',
     '''class Root(QWidget):
    """浅色圆角背景（纯色，不用渐变）。"""

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(0, 0, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect.x(), rect.y(), rect.width(), rect.height(), 16, 16)
        p.fillPath(path, QColor(PAGE_BG))
        p.setPen(QColor("#E4E8EF"))
        p.drawPath(path)
        p.end()'''),

    (MW,
     'title.setStyleSheet("color:#B08C9E; font-size:10.5px; letter-spacing:2px;")',
     'title.setStyleSheet("color:#98A2B3; font-size:10.5px; letter-spacing:1.5px;")'),

    (MW,
     'b.setIcon(make_icon(name, "#C08CA4", 14))',
     'b.setIcon(make_icon(name, "#98A2B3", 14))'),

    (MW,
     '''            "QPushButton{background:transparent; border-radius:15px;}"
            "QPushButton:hover{background:#FFDCE9;}"''',
     '''            "QPushButton{background:transparent; border-radius:15px;}"
            "QPushButton:hover{background:#F1F3F7;}"'''),

    (MW,
     '''            "#Sidebar{background:rgba(255,255,255,0.55);"
            "border-top-left-radius:20px; border-bottom-left-radius:20px;"
            "border-right:1px solid #FFE1EE;}"''',
     '''            "#Sidebar{background:#FFFFFF;"
            "border-top-left-radius:16px; border-bottom-left-radius:16px;"
            "border-right:1px solid #EFF2F7;}"'''),

    (MW,
     '''        logo.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:1,"
            f"stop:0 #FF9CC6, stop:1 {PRIMARY});"
            "border-radius:21px; color:#FFFFFF; font-size:20px; font-weight:800;"
        )''',
     '''        logo.setStyleSheet(
            f"background:{PRIMARY};"
            "border-radius:11px; color:#FFFFFF; font-size:18px; font-weight:800;"
        )'''),

    (MW,
     'logo.setFixedSize(42, 42)',
     'logo.setFixedSize(38, 38)'),

    (MW,
     'sub.setStyleSheet("font-size:8px; color:#C09CAE; letter-spacing:1.5px;")',
     'sub.setStyleSheet("font-size:8px; color:#A6AEBB; letter-spacing:1.2px;")'),

    (MW,
     'b.setIcon(make_icon(icon, "#B07E96", 18))',
     'b.setIcon(make_icon(icon, "#8B95A3", 18))'),

    (MW,
     'make_icon(nm, "#FFFFFF" if checked else "#B07E96", 18)',
     'make_icon(nm, PRIMARY_DARK if checked else "#8B95A3", 18)'),

    (MW,
     'card = Card(soft=False, shadow=False, radius=14, fill="#FFFFFF", border="#FFE1EE")',
     'card = Card(soft=False, shadow=False, radius=12, fill="#FAFBFC", border="#EFF2F7")'),

    (MW,
     'self.mode_label.setStyleSheet("font-size:10px; color:#B08C9E;")',
     'self.mode_label.setStyleSheet("font-size:10px; color:#98A2B3;")'),

    (MW,
     'ver.setStyleSheet("color:#CDB2BF; font-size:9.5px;")',
     'ver.setStyleSheet("color:#B6BEC9; font-size:9.5px;")'),

    (MW,
     'with_shadow(self.root, blur=36, dy=8, color=(238, 90, 148, 48))',
     'with_shadow(self.root, blur=24, dy=6, color=(90, 105, 130, 40))'),

    # ---------------- pages：首页 hero ----------------
    (PG,
     '''        self.hero = GradientCard()
        self.hero.setMinimumHeight(210)''',
     '''        self.hero = GradientCard()
        self.hero.setMinimumHeight(172)'''),

    (PG,
     'self.greet.setStyleSheet("color:#FFFFFF; font-size:22px; font-weight:700;")',
     'self.greet.setStyleSheet("color:#1F2937; font-size:21px; font-weight:700;")'),

    (PG,
     'self.hint.setStyleSheet("color:rgba(255,255,255,0.88); font-size:12.5px;")',
     'self.hint.setStyleSheet("color:#8B95A3; font-size:12.5px;")'),

    (PG,
     '''            "QComboBox{background:rgba(255,255,255,0.94); border:none; border-radius:12px;"
            "padding:0 14px; color:#3B2731; font-weight:600; font-size:13px;}"
            "QComboBox::drop-down{border:none; width:24px;}"''',
     '''            "QComboBox{background:#FFFFFF; border:1px solid #E3E8EF; border-radius:10px;"
            "padding:0 14px; color:#1F2937; font-weight:600; font-size:13px;}"
            "QComboBox::drop-down{border:none; width:26px;}"'''),

    (PG,
     '''            "QPushButton{background:#FFFFFF; color:#DE3B7D; border-radius:23px;"
            "font-size:15px; font-weight:700; padding:0 26px;}"
            "QPushButton:hover{background:#FFF1F7;}"
            "QPushButton:pressed{background:#FFE3EF;}"
            "QPushButton:disabled{background:rgba(255,255,255,0.55); color:#FFFFFF;}"''',
     '''            "QPushButton{background:#E9558A; color:#FFFFFF; border-radius:10px;"
            "font-size:14px; font-weight:600; padding:0 26px;}"
            "QPushButton:hover{background:#EF6999;}"
            "QPushButton:pressed{background:#C33F6F;}"
            "QPushButton:disabled{background:#F3C9D8; color:#FFFFFF;}"'''),

    (PG,
     '''            "QProgressBar{background:rgba(255,255,255,0.35); border:none; border-radius:4px;}"
            "QProgressBar::chunk{background:#FFFFFF; border-radius:4px;}"''',
     '''            "QProgressBar{background:#EAEDF2; border:none; border-radius:4px;}"
            "QProgressBar::chunk{background:#E9558A; border-radius:4px;}"'''),

    (PG,
     'self.status.setStyleSheet("color:rgba(255,255,255,0.95); font-size:11.5px;")',
     'self.status.setStyleSheet("color:#8B95A3; font-size:11.5px;")'),

    (PG,
     'tabs = Card(shadow=False, radius=12, fill="#FFE9F3", border=None)',
     'tabs = Card(shadow=False, radius=10, fill="#F3F5F8", border=None)'),
]

changed = 0
for path, old, new in edits:
    s = path.read_text("utf-8")
    if old not in s:
        print("MISS", path.name, "→", old.strip().splitlines()[0][:70])
        continue
    path.write_text(s.replace(old, new, 1), "utf-8")
    changed += 1

print("applied", changed, "of", len(edits))