"""1.6.5 追加：AI 助手入口（标题栏按钮 + 主窗口 open_ai + 模组卡片一键翻译 + ai 图标）"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------- 1) theme.py 增加 ai 图标 ----------
THEME = ROOT / "ui" / "theme.py"
t = THEME.read_text("utf-8")
anchor = '''    elif name == "refresh":
        p.drawArc(QRectF(s * 0.2, s * 0.2, s * 0.6, s * 0.6), 60 * 16, 280 * 16)
        p.drawLine(QPointF(s * 0.45, s * 0.12), QPointF(s * 0.74, s * 0.19))
        p.drawLine(QPointF(s * 0.74, s * 0.19), QPointF(s * 0.76, s * 0.46))
'''
new_branch = anchor + '''    elif name == "ai":
        # 四角星 + 小点，代表 AI
        p.drawLine(QPointF(c, s * 0.16), QPointF(c, s * 0.54))
        p.drawLine(QPointF(s * 0.16, c), QPointF(s * 0.54, c))
        p.drawLine(QPointF(s * 0.3, s * 0.3), QPointF(s * 0.4, s * 0.4))
        p.drawLine(QPointF(s * 0.4, s * 0.3), QPointF(s * 0.3, s * 0.4))
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.74, s * 0.72), s * 0.1, s * 0.1)
'''
assert anchor in t, "theme refresh anchor missing"
if 'elif name == "ai":' not in t:
    t = t.replace(anchor, new_branch, 1)
    THEME.write_text(t, "utf-8")
    print("theme.py: ai 图标已加")
else:
    print("theme.py: 已有 ai 图标")

# ---------- 2) main_window.py 标题栏按钮 + open_ai ----------
MW = ROOT / "ui" / "main_window.py"
m = MW.read_text("utf-8")

anchor = '''        self.account_btn.clicked.connect(win.open_account)
        lay.addWidget(self.account_btn)'''
new = '''        self.account_btn.clicked.connect(win.open_account)
        lay.addWidget(self.account_btn)
        self.ai_btn = QPushButton("  AI 助手")
        self.ai_btn.setObjectName("Ghost")
        self.ai_btn.setCursor(Qt.PointingHandCursor)
        self.ai_btn.setIcon(make_icon("ai", _theme.PRIMARY_DARK, 14))
        self.ai_btn.setFixedHeight(28)
        self.ai_btn.setToolTip("内置 AI：聊天 / 翻译模组英文 / 启动排错（不用填 Key）")
        self.ai_btn.clicked.connect(win.open_ai)
        lay.addWidget(self.ai_btn)
        lay.addSpacing(4)'''
assert anchor in m, "main_window titlebar anchor missing"
if "self.ai_btn" not in m:
    m = m.replace(anchor, new, 1)
else:
    print("main_window: ai_btn 已存在")

# 加 open_ai 方法（插在 open_account 之前）
marker = "    def open_account(self):"
open_ai = '''    def open_ai(self, seed_text=""):
        """打开内置 AI 助手。"""
        from .ai_dialog import AIAssistantDialog
        dlg = AIAssistantDialog(self, seed_text=seed_text)
        dlg.exec()

'''
assert marker in m, "open_account anchor missing"
if "def open_ai(self" not in m:
    m = m.replace(marker, open_ai + marker, 1)
    MW.write_text(m, "utf-8")
    print("main_window: open_ai 已加")
else:
    print("main_window: open_ai 已存在")

# ---------- 3) pages.py 模组卡片加「AI 翻译」 ----------
PAGES = ROOT / "ui" / "pages.py"
p = PAGES.read_text("utf-8")

anchor = '''        raw = (hit.get("description") or "").strip()
        if len(raw) > 78:
            raw = raw[:78].rstrip() + "…"
        desc = QLabel(raw)'''
new = '''        raw = (hit.get("description") or "").strip()
        if len(raw) > 78:
            raw = raw[:78].rstrip() + "…"
        desc = QLabel(raw)
        desc._raw_en = (hit.get("description") or "").strip()'''
assert anchor in p, "pages desc anchor missing"
p = p.replace(anchor, new, 1)

# 详情按钮左边加一个「译」按钮
anchor2 = '''        detail_btn = QPushButton("详情")'''
new2 = '''        trans_btn = QPushButton("译")
        trans_btn.setObjectName("Ghost")
        trans_btn.setCursor(Qt.PointingHandCursor)
        trans_btn.setFixedHeight(28)
        trans_btn.setFixedWidth(34)
        trans_btn.setToolTip("把这段英文简介翻译成中文（内置 AI）")
        trans_btn.clicked.connect(lambda _=False, d=desc, b=trans_btn: self.ai_translate(d, b))
        bottom.addWidget(trans_btn)
        detail_btn = QPushButton("详情")'''
assert anchor2 in p, "pages detail btn anchor missing"
p = p.replace(anchor2, new2, 1)

# 加 ai_translate 方法（插在 open_detail 之前）
marker3 = "    def open_detail(self, hit):"
method = '''    def ai_translate(self, desc_label, btn):
        """单个模组的英文简介 → 中文，点一次翻一次。"""
        from core import ai
        from .workers import run_job

        text = getattr(desc_label, "_raw_en", "") or desc_label.text()
        if getattr(desc_label, "_translated", None):
            desc_label.setText(desc_label._translated)
            return
        if not text:
            return
        btn.setEnabled(False)
        btn.setText("…")

        def work(sig):
            return ai.translate(text)

        job = run_job(work)

        def done(res):
            btn.setEnabled(True)
            btn.setText("译")
            if res.get("ok"):
                zh = (res.get("text") or "").strip()
                if len(zh) > 78:
                    zh = zh[:78].rstrip() + "…"
                desc_label._translated = zh
                desc_label.setText(zh)
                self.status.setText("已翻译（再点一下恢复英文）")
            else:
                self.status.setText("翻译失败：" + str(res.get("error"))[:60])

        job.signals.done.connect(done)  # noqa: SLF001
        job.signals.error.connect(lambda m: done({"ok": False, "error": m}))

'''
assert marker3 in p, "pages open_detail anchor missing"
if "def ai_translate" not in p:
    p = p.replace(marker3, method + marker3, 1)
    PAGES.write_text(p, "utf-8")
    print("pages.py: ai_translate 已加")
else:
    print("pages.py: 已存在")

print("done")
