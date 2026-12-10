import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\theme.py")
s = p.read_text("utf-8")

old = '''        if self._pix is not None:
            p.save()
            p.setClipPath(circle)
            pm = self._pix.scaled(int(rect.width()) * 2, int(rect.height()) * 2,
                                  Qt.KeepAspectRatioByExpanding, Qt.FastTransformation)
            p.drawPixmap(int(rect.x()), int(rect.y()), pm)
            p.restore()'''
new = '''        if self._pix is not None:
            p.save()
            p.setClipPath(circle)
            dpr = float(self.devicePixelRatioF() or 1.0)
            w = max(1, int(round(rect.width() * dpr)))
            h = max(1, int(round(rect.height() * dpr)))
            pm = self._pix.scaled(w, h, Qt.KeepAspectRatioByExpanding,
                                  Qt.SmoothTransformation)
            pm.setDevicePixelRatio(dpr)
            # 居中绘制（原实现按左上角贴 2 倍图，等于把脸裁掉了只剩左上角）
            p.drawPixmap(QPointF(rect.center().x() - pm.width() / dpr / 2,
                                 rect.center().y() - pm.height() / dpr / 2), pm)
            p.restore()'''
assert s.count(old) == 1
s = s.replace(old, new)
if "QPointF" not in s.split("class Avatar")[0]:
    s = s.replace("from PySide6.QtCore import Qt", "from PySide6.QtCore import QPointF, Qt", 1)
p.write_text(s, "utf-8")
print("avatar fixed", "QPointF" in s)