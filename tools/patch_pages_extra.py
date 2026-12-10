import io, re, pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# 1) theme.py 增加 globe / user / pack 图标
t = (root / "ui/theme.py").read_text("utf-8")
icons = '''    elif name == "globe":
        p.drawEllipse(QPointF(c, c), s * 0.31, s * 0.31)
        p.drawEllipse(QPointF(c, c), s * 0.13, s * 0.31)
        p.drawLine(QPointF(s * 0.19, c), QPointF(s * 0.81, c))
    elif name == "user":
        p.drawEllipse(QPointF(c, s * 0.36), s * 0.16, s * 0.16)
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.82)
        path.cubicTo(s * 0.22, s * 0.56, s * 0.78, s * 0.56, s * 0.8, s * 0.82)
        p.drawPath(path)
    elif name == "pack":
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.28, s * 0.64, s * 0.48), 3, 3)
        p.drawLine(QPointF(s * 0.18, s * 0.44), QPointF(s * 0.82, s * 0.44))
        p.drawLine(QPointF(c, s * 0.44), QPointF(c, s * 0.76))
'''
if 'name == "globe"' not in t:
    idx = t.index('    p.end()\n    pm.setDevicePixelRatio(ss)')
    t = t[:idx] + icons + t[idx:]
    (root / "ui/theme.py").write_text(t, "utf-8")
    print("theme.py: icons added")
else:
    print("theme.py: icons exist")

# 2) pages_extra 修正 API 名
p = (root / "ui/pages_extra.py").read_text("utf-8")
n = p.count("set_text_initial")
p = p.replace("set_text_initial", "setText_initial")
print("setText_initial fixed:", n)
(root / "ui/pages_extra.py").write_text(p, "utf-8")