import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\detail_dialog.py")
s = p.read_text("utf-8")

s = s.replace('''    t = t.replace("**", "").replace("__", "").replace("`", "")
    t = re.sub(r"\\n{3,}", "\\n\\n", t)
    return t.strip()''',
'''    t = t.replace("**", "").replace("__", "").replace("`", "")
    t = re.sub(r"(?m)^\\s*[-*_=]{3,}\\s*$", "", t)      # 去掉分隔线
    t = re.sub(r"(?m)^\\s*[-*]\\s+", "· ", t)           # 列表符号统一
    t = re.sub(r"[ \\t]{2,}", " ", t)
    t = re.sub(r"\\n{3,}", "\\n\\n", t)
    t = re.sub(r"\\n\\s*\\n\\s*\\n+", "\\n\\n", t)
    return t.strip()''')

s = s.replace('''        self.desc.setStyleSheet(
            f"QTextBrowser{{background:transparent; border:none; color:{MUTED};"
            "font-size:12.5px;}}")''',
'''        self.desc.setStyleSheet(
            f"QTextBrowser{{background:{CARD}; border:none; color:{INK};"
            "font-size:12.5px;}}")''')

s = s.replace('''        self.vlist.setStyleSheet(
            f"QListWidget{{border:1px solid {BORDER}; border-radius:10px;"
            "padding:4px; font-size:12.5px;} QListWidget::item{padding:6px 8px;}")''',
'''        self.vlist.setStyleSheet(
            f"QListWidget{{background:{CARD}; border:1px solid {BORDER};"
            "border-radius:10px; padding:4px; font-size:12.5px; outline:none;}"
            f" QListWidget::item{{padding:6px 8px; color:{INK};"
            " border-radius:7px;}"
            f" QListWidget::item:selected{{background:{PRIMARY_SOFT};"
            f" color:{PRIMARY_DARK};}}"
            f" QListWidget::item:hover{{background:{PRIMARY_SOFT};}}")''')

s = s.replace('''from .theme import (BORDER, CARD, MUTED, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT,
                    Badge, HLine, icon_button, label)''',
'''from .theme import (BORDER, CARD, INK, MUTED, PRIMARY, PRIMARY_DARK,
                    PRIMARY_SOFT, Badge, HLine, icon_button, label)''')

p.write_text(s, "utf-8")
print("styled:", "QListWidget::item:selected" in s and "INK" in s)