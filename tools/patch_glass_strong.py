from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ============ 1) theme.py：更明显的玻璃质感
p = root / "ui" / "theme.py"
t = p.read_text("utf-8")

old = '''def _glass_qss() -> str:
    """灵动视效：半透明面板、渐变按钮、柔和高光。"""
    c = _CURRENT
    primary, dark = c["primary"], c["primary_dark"]
    ink, muted = c["ink"], c["muted"]
    return f"""
QLineEdit, QComboBox, QSpinBox {{
    background: rgba(255,255,255,0.70);
    border: 1px solid rgba(255,255,255,0.92);
    border-radius: 12px;
    padding: 6px 10px;
    selection-background-color: {primary};
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1px solid {primary};
    background: rgba(255,255,255,0.88);
}}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {primary}, stop:1 {dark});
    border: 1px solid rgba(255,255,255,0.5);
    border-radius: 13px;
    color: #FFFFFF;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    border: 1px solid #FFFFFF;
}}
QPushButton#Ghost {{
    background: rgba(255,255,255,0.55);
    border: 1px solid rgba(255,255,255,0.9);
    border-radius: 12px;
    color: {ink};
}}
QPushButton#Ghost:hover {{
    background: rgba(255,255,255,0.86);
}}
QListWidget {{
    background: rgba(255,255,255,0.55);
    border: 1px solid rgba(255,255,255,0.9);
    border-radius: 14px;
}}
QScrollBar::handle:vertical {{
    background: rgba(120,132,150,0.30);
    border-radius: 4px;
}}
QToolTip {{ border-radius: 10px; }}
QLabel#Muted, QLabel#MutedSm {{ color: {muted}; }}
"""'''

new = '''def _glass_qss() -> str:
    """灵动视效（液态玻璃）：明显半透的磨砂面板 + 光边 + 渐变按钮。"""
    c = _CURRENT
    primary, dark = c["primary"], c["primary_dark"]
    ink, muted = c["ink"], c["muted"]
    light = c["primary_light"]
    return f"""
QLineEdit, QComboBox, QSpinBox {{
    background: rgba(255,255,255,0.42);
    border: 1.5px solid rgba(255,255,255,0.85);
    border-radius: 12px;
    padding: 6px 10px;
    color: {ink};
    selection-background-color: {primary};
}}
QLineEdit:hover, QComboBox:hover {{
    background: rgba(255,255,255,0.62);
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1.5px solid {primary};
    background: rgba(255,255,255,0.78);
}}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {light}, stop:0.35 {primary}, stop:1 {dark});
    border: 1.5px solid rgba(255,255,255,0.72);
    border-radius: 13px;
    color: #FFFFFF;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    border: 1.5px solid #FFFFFF;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FFFFFF, stop:0.3 {light}, stop:1 {primary});
}}
QPushButton#Primary:pressed {{
    background: {dark};
}}
QPushButton#Soft, QPushButton#Ghost {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255,255,255,0.86), stop:1 rgba(255,255,255,0.52));
    border: 1.2px solid rgba(255,255,255,0.92);
    border-radius: 12px;
    color: {ink};
}}
QPushButton#Soft:hover, QPushButton#Ghost:hover {{
    background: rgba(255,255,255,0.95);
    border: 1.2px solid {light};
}}
QListWidget {{
    background: rgba(255,255,255,0.42);
    border: 1.2px solid rgba(255,255,255,0.88);
    border-radius: 14px;
}}
QListWidget::item:selected {{
    background: rgba(255,255,255,0.75);
    color: {ink};
}}
QScrollBar::handle:vertical {{
    background: rgba(255,255,255,0.85);
    border-radius: 4px;
}}
QToolTip {{ border-radius: 10px; }}
QLabel#Muted, QLabel#MutedSm {{ color: {muted}; }}
"""'''

assert old in t
t = t.replace(old, new, 1)

# ---- Card 玻璃画法：更明显的磨砂 + 白边 + 内高光 + 底部冷色反光
old = '''        if GLASS:
            col = QLinearGradient(r.topLeft(), r.bottomRight())
            col.setColorAt(0.0, QColor(255, 255, 255, 250))
            col.setColorAt(0.55, QColor(254, 255, 255, 242))
            col.setColorAt(1.0, QColor(251, 253, 255, 230))
            p.fillPath(path, col)
            p.setPen(QPen(QColor(255, 255, 255, 240), 1))
            p.drawPath(path)
            p.end()
            return'''
new = '''        if GLASS:
            # 底色：上白下淡蓝的半透玻璃
            col = QLinearGradient(r.topLeft(), r.bottomRight())
            base_tint = QColor(_CURRENT["primary_soft"])
            c0 = QColor(255, 255, 255, 236)
            c1 = QColor(255, 255, 255, 208)
            c2 = QColor(base_tint.red(), base_tint.green(), base_tint.blue(), 196)
            col.setColorAt(0.0, c0)
            col.setColorAt(0.5, c1)
            col.setColorAt(1.0, c2)
            p.fillPath(path, col)

            # 左上角高光（液态玻璃的关键观感）
            gloss = QLinearGradient(r.topLeft(), QPointF(r.center().x(), r.center().y()))
            g0 = QColor(255, 255, 255, 130)
            g1 = QColor(255, 255, 255, 0)
            gloss.setColorAt(0.0, g0)
            gloss.setColorAt(1.0, g1)
            p.fillPath(path, gloss)

            # 白边 + 内描线
            p.setPen(QPen(QColor(255, 255, 255, 235), 1.6))
            p.drawPath(path)
            inner = QPainterPath()
            ir = r.adjusted(2.2, 2.2, -2.2, -2.2)
            inner.addRoundedRect(ir, max(2.0, self.radius - 2.2), max(2.0, self.radius - 2.2))
            p.setPen(QPen(QColor(255, 255, 255, 70), 1))
            p.drawPath(inner)
            p.end()
            return'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("theme.py glass patched")

# ============ 2) Root 背景：更强渐变与光斑
p2 = root / "ui" / "main_window.py"
t2 = p2.read_text("utf-8")
old = '''        if _theme.GLASS:
            g = QLinearGradient(rect.topLeft(), rect.bottomRight())
            g.setColorAt(0.0, QColor("#FFFFFF"))
            g.setColorAt(0.5, QColor(PAGE_BG))
            tint = QColor(_theme.PRIMARY_SOFT).lighter(106)
            g.setColorAt(1.0, tint)
            p.fillPath(path, g)
            p.setClipPath(path)
            spot = QRadialGradient(rect.width() * 0.16, rect.height() * 0.08,
                                   max(rect.width(), rect.height()) * 0.75)
            c1 = QColor(PRIMARY); c1.setAlpha(16)
            c2 = QColor(PRIMARY); c2.setAlpha(0)
            spot.setColorAt(0.0, c1)
            spot.setColorAt(1.0, c2)
            p.fillRect(rect, spot)
            spot2 = QRadialGradient(rect.width() * 0.95, rect.height() * 0.95,
                                    max(rect.width(), rect.height()) * 0.6)
            d1 = QColor(_theme.PRIMARY_LIGHT); d1.setAlpha(26)
            d2 = QColor(_theme.PRIMARY_LIGHT); d2.setAlpha(0)
            spot2.setColorAt(0.0, d1)
            spot2.setColorAt(1.0, d2)
            p.fillRect(rect, spot2)'''
new = '''        if _theme.GLASS:
            g = QLinearGradient(rect.topLeft(), rect.bottomRight())
            g.setColorAt(0.0, QColor("#FFFFFF"))
            g.setColorAt(0.28, QColor(_theme.PRIMARY_SOFT).lighter(101))
            g.setColorAt(0.62, QColor(_theme.PRIMARY_SOFT).lighter(94))
            tint = QColor(_theme.PRIMARY_LIGHT)
            tint.setAlpha(150)
            g.setColorAt(1.0, tint)
            p.fillPath(path, g)
            p.setClipPath(path)
            # 左上大光斑
            spot = QRadialGradient(rect.width() * 0.14, rect.height() * 0.06,
                                   max(rect.width(), rect.height()) * 0.85)
            c1 = QColor(PRIMARY); c1.setAlpha(58)
            c2 = QColor(PRIMARY); c2.setAlpha(0)
            spot.setColorAt(0.0, c1)
            spot.setColorAt(1.0, c2)
            p.fillRect(rect, spot)
            # 右下冷光斑
            spot2 = QRadialGradient(rect.width() * 0.96, rect.height() * 0.96,
                                    max(rect.width(), rect.height()) * 0.8)
            d1 = QColor(_theme.PRIMARY_LIGHT); d1.setAlpha(92)
            d2 = QColor(_theme.PRIMARY_LIGHT); d2.setAlpha(0)
            spot2.setColorAt(0.0, d1)
            spot2.setColorAt(1.0, d2)
            p.fillRect(rect, spot2)
            # 斜向反光带
            band = QLinearGradient(rect.width() * 0.55, 0, rect.width() * 0.9, rect.height())
            b0 = QColor(255, 255, 255, 0)
            b1 = QColor(255, 255, 255, 120)
            b2 = QColor(255, 255, 255, 0)
            band.setColorAt(0.0, b0)
            band.setColorAt(0.45, b1)
            band.setColorAt(1.0, b2)
            p.fillRect(rect, band)'''
assert old in t2
t2 = t2.replace(old, new, 1)
p2.write_text(t2, "utf-8")
print("main_window root glass patched")
