import pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---------- pages.py ----------
p = root / "ui/pages.py"
s = p.read_text("utf-8")

# 账户卡加「切换账号」
old = '''        self.login_btn = QPushButton("微软登录")
        self.login_btn.setObjectName("Ghost")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.clicked.connect(self.on_account_click)
        av.addWidget(self.login_btn)'''
new = '''        self.switch_btn = QPushButton("切换")
        self.switch_btn.setObjectName("Soft")
        self.switch_btn.setFixedWidth(52)
        self.switch_btn.setCursor(Qt.PointingHandCursor)
        self.switch_btn.setToolTip("多账号管理与切换")
        self.switch_btn.clicked.connect(self.open_accounts)
        av.addWidget(self.switch_btn)
        self.login_btn = QPushButton("微软登录")
        self.login_btn.setObjectName("Ghost")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.clicked.connect(self.on_account_click)
        av.addWidget(self.login_btn)'''
assert s.count(old) == 1
s = s.replace(old, new)

# 弹出账号管理
s = s.replace('''    def on_account_click(self):''',
              '''    def open_accounts(self):
        from .dialogs import AccountDialog
        AccountDialog(self.win).exec()
        self.refresh_account()

    def on_account_click(self):''')

# 崩溃弹窗
s = s.replace('''    def _on_exit(self, code):
        self.kill_btn.setVisible(False)''',
              '''    def _on_exit(self, code):
        if code not in (0, None):
            try:
                from core import crash
                from .dialogs import CrashDialog
                self.append_log("[崩溃] 游戏异常退出，正在分析日志…")
                CrashDialog(self.win, crash.summarize()).exec()
            except Exception as e:  # noqa: BLE001
                self.append_log(f"[崩溃] 分析失败：{e}")
        self.kill_btn.setVisible(False)''')

# 快捷入口页索引（新增实例页后向后挪一位）
s = s.replace('''        for text, icon, page in (("下载新版本", "download", 1),
                                 ("浏览模组", "mods", 2),
                                 ("管理 Java", "java", 3)):''',
              '''        for text, icon, page in (("下载新版本", "download", 2),
                                 ("浏览模组", "mods", 3),
                                 ("管理 Java", "java", 6)):''')
p.write_text(s, "utf-8")
print("pages:", "open_accounts" in s, "| crash:", "CrashDialog(self.win" in s)

# ---------- main_window.py ----------
m = root / "ui/main_window.py"
t = m.read_text("utf-8")

t = t.replace("from .pages_extra import ContentPage, OnlinePage, SkinPage",
              "from .pages_extra import ContentPage, OnlinePage, SkinPage\n"
              "from .instance_page import InstancePage")

import re
t = re.sub(r"    ITEMS = \[[\s\S]*?\]\n",
           '    ITEMS = [("启动", "play"), ("实例", "pack"), ("版本", "download"),\n'
           '             ("资源", "mods"), ("联机", "globe"), ("皮肤", "user"),\n'
           '             ("Java", "java"), ("设置", "settings")]\n',
           t, count=1)

block = re.search(r"        self\.home = HomePage\(self\)[\s\S]*?self\.stack\.addWidget\(page\)\n", t)
assert block
new_block = '''        self.home = HomePage(self)
        self.instances = InstancePage(self)
        self.download = DownloadPage(self)
        self.content = ContentPage(self)
        self.online = OnlinePage(self)
        self.skin = SkinPage(self)
        self.java_page = JavaPage(self)
        self.settings = SettingsPage(self)
        for page in (self.home, self.instances, self.download, self.content,
                     self.online, self.skin, self.java_page, self.settings):
            self.stack.addWidget(page)
'''
t = t[:block.start()] + new_block + t[block.end():]

g = re.search(r"        if index == 0:\n[\s\S]*?self\.java_page\.refresh\(\)\n", t)
assert g
new_goto = '''        if index == 0:
            self.home.refresh()
        elif index == 1:
            self.instances.refresh()
        elif index == 2:
            if not self.manifest:
                self.ensure_manifest(lambda _: self.download.rebuild())
        elif index == 3:
            self.content.refresh()
        elif index == 4:
            self.online.refresh()
        elif index == 5:
            self.skin.refresh()
        elif index == 6:
            self.java_page.refresh()
'''
t = t[:g.start()] + new_goto + t[g.end():]

# refresh_all 也带上实例页
t = t.replace("        for page in (self.download, self.content, self.online, self.skin):",
              "        for page in (self.instances, self.download, self.content, self.online, self.skin):")

m.write_text(t, "utf-8")
print("main:", "InstancePage(self)" in t)