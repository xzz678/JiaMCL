import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

d = root / "ui/dialogs.py"
s = d.read_text("utf-8")
s = s.replace("from .theme import Badge, Card, HLine, icon_button, label, make_icon",
              "from .theme import CARD, Badge, Card, HLine, icon_button, label, make_icon")
s = s.replace('''        self.setWindowTitle("账号管理")
        self.setFixedSize(520, 480)''',
              '''        self.setWindowTitle("账号管理")
        self.setFixedSize(520, 480)
        self.setStyleSheet(f"QDialog{{background:{CARD};}}")''')
s = s.replace('''        self.setWindowTitle("游戏崩溃分析")
        self.resize(640, 520)''',
              '''        self.setWindowTitle("游戏崩溃分析")
        self.resize(640, 520)
        self.setStyleSheet(f"QDialog{{background:{CARD};}}")''')
# 打开时同步配置里的账号
s = s.replace('''    def _fill(self):
        while self.list_box.count():''',
              '''    def _fill(self):
        try:
            accounts.sync_from_config()
        except Exception:
            pass
        while self.list_box.count():''')
d.write_text(s, "utf-8")
print("dialogs ok:", "sync_from_config" in s and "QDialog{{background" in s)

ip = root / "ui/instance_page.py"
t = ip.read_text("utf-8")
t = t.replace('dup = icon_button("folder", PRIMARY_DARK, 15, "", "Soft", "复制实例")',
              'dup = icon_button("pack", PRIMARY_DARK, 15, "", "Soft", "复制实例")')
ip.write_text(t, "utf-8")
print("icon ok:", '"pack", PRIMARY_DARK, 15, "", "Soft", "复制实例"' in t)