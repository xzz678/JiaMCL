from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ================= theme.py：GlassBlobs =================
p = root / "ui" / "theme.py"
t = p.read_text("utf-8")

t = t.replace("import os\n", "import math\nimport os\n", 1)
t = t.replace("from PySide6.QtCore import QPointF, QRectF, Qt",
              "from PySide6.QtCore import QPointF, QRectF, QTimer, Qt", 1)

anchor = "class GradientCard(QFrame):"
blob_cls = '''class GlassBlobs(QWidget):
    """灵动视效的背景光斑：几团缓慢漂移的柔光，可整体关闭。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self._t = 0.0
        self._poll = QTimer(self)
        self._poll.setInterval(33)
        self._poll.timeout.connect(self._step)
        self.enabled = True

    def set_active(self, on):
        self.enabled = bool(on)
        if on and GLASS:
            self._poll.start()
            self.show()
        else:
            self._poll.stop()
            self.hide()
        self.update()

    def _step(self):
        self._t += 0.012
        self.update()

    def paintEvent(self, event):  # noqa: N802
        if not GLASS or not self.enabled:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = max(1, self.width()), max(1, self.height())
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 16, 16)
        p.setClipPath(clip)

        primary = QColor(_CURRENT["primary"])
        light = QColor(_CURRENT["primary_light"])
        deep = QColor(_CURRENT["primary_dark"])
        white = QColor(255, 255, 255)
        t = self._t
        blobs = (
            # (x, y, 半径系数, 颜色, 中心透明度)
            (0.30 + 0.17 * math.sin(t * 0.85),
             0.20 + 0.15 * math.cos(t * 1.05), 0.72, primary, 66),
            (0.76 + 0.13 * math.cos(t * 0.65 + 1.2),
             0.80 + 0.11 * math.sin(t * 0.78 + 0.4), 0.62, light, 104),
            (0.58 + 0.15 * math.sin(t * 0.52 + 2.3),
             0.34 + 0.13 * math.cos(t * 0.61 + 1.7), 0.48, white, 82),
            (0.12 + 0.12 * math.cos(t * 0.72 + 0.9),
             0.74 + 0.13 * math.sin(t * 0.57 + 2.1), 0.52, deep, 40),
            (0.88 + 0.10 * math.sin(t * 0.47 + 3.1),
             0.14 + 0.10 * math.cos(t * 0.55 + 2.7), 0.40, white, 60),
        )
        for fx, fy, fr, col, alpha in blobs:
            cx, cy = fx * w, fy * h
            rad = max(w, h) * fr
            g = QRadialGradient(cx, cy, rad)
            c0 = QColor(col)
            c0.setAlpha(alpha)
            c1 = QColor(col)
            c1.setAlpha(int(alpha * 0.45))
            c2 = QColor(col)
            c2.setAlpha(0)
            g.setColorAt(0.0, c0)
            g.setColorAt(0.55, c1)
            g.setColorAt(1.0, c2)
            p.fillRect(self.rect(), g)
        p.end()


'''
assert anchor in t
t = t.replace(anchor, blob_cls + anchor, 1)

# ================= main_window.py =================
p2 = root / "ui" / "main_window.py"
t2 = p2.read_text("utf-8")

old = '''        self.root = Root()
        with_shadow(self.root, blur=24, dy=6, color=(90, 105, 130, 40))
        outer.addWidget(self.root)'''
new = '''        self.root = Root()
        with_shadow(self.root, blur=24, dy=6, color=(90, 105, 130, 40))
        outer.addWidget(self.root)

        # 灵动视效的漂移光斑，垫在所有内容下面
        self.blobs = _theme.GlassBlobs(self.root)
        self.blobs.setGeometry(self.root.rect())
        self.blobs.lower()'''
assert old in t2
t2 = t2.replace(old, new, 1)

old = '''    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)'''
new = '''    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        blobs = getattr(self, "blobs", None)
        if blobs is not None:
            blobs.setGeometry(self.root.rect())
            blobs.lower()'''
assert old in t2
t2 = t2.replace(old, new, 1)

# apply_visual_fx：玻璃 / 光斑开关同步
anchor = "    def open_ai(self, seed_text=\"\"):"
fx = '''    def apply_visual_fx(self):
        """玻璃开关 / 光斑动画开关同步到背景层。"""
        blobs = getattr(self, "blobs", None)
        if blobs is None:
            return
        try:
            from core.config import cfg as _cfg
            want = bool(_cfg.get("glass_blobs", True))
        except Exception:
            want = True
        blobs.set_active(want and bool(getattr(_theme, "GLASS", False)))
        blobs.setGeometry(self.root.rect())
        blobs.lower()
        self.root.update()

'''
assert anchor in t2
t2 = t2.replace(anchor, fx + anchor, 1)

p.write_text(t, "utf-8")
p2.write_text(t2, "utf-8")
print("blobs added")
