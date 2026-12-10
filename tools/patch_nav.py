import pathlib, re
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
p = root / "ui/main_window.py"
s = p.read_text("utf-8")

# ITEMS 去掉模组
s = re.sub(r"    ITEMS = \[[\s\S]*?\]\n",
           '    ITEMS = [("启动", "play"), ("版本", "download"), ("资源", "pack"),\n'
           '             ("联机", "globe"), ("皮肤", "user"),\n'
           '             ("Java", "java"), ("设置", "settings")]\n',
           s, count=1)

# 页面装配
m = re.search(r"        self\.home = HomePage\(self\)[\s\S]*?self\.stack\.addWidget\(page\)\n", s)
assert m
new = '''        self.home = HomePage(self)
        self.download = DownloadPage(self)
        self.content = ContentPage(self)
        self.online = OnlinePage(self)
        self.skin = SkinPage(self)
        self.java_page = JavaPage(self)
        self.settings = SettingsPage(self)
        for page in (self.home, self.download, self.content, self.online,
                     self.skin, self.java_page, self.settings):
            self.stack.addWidget(page)
'''
s = s[:m.start()] + new + s[m.end():]

# goto_page
g = re.search(r"        if index == 0:\n[\s\S]*?self\.java_page\.refresh\(\)\n", s)
assert g
new_goto = '''        if index == 0:
            self.home.refresh()
        elif index == 1:
            if not self.manifest:
                self.ensure_manifest(lambda _: self.download.rebuild())
        elif index == 2:
            self.content.refresh()
        elif index == 3:
            self.online.refresh()
        elif index == 4:
            self.skin.refresh()
        elif index == 5:
            self.java_page.refresh()
'''
s = s[:g.start()] + new_goto + s[g.end():]

# 游戏目录切换后的整体刷新
if "def refresh_all" not in s:
    s = s.replace("    # ---------- 页面切换 ----------",
                  '''    # ---------- 目录切换 ----------
    def refresh_all(self):
        try:
            self.home.refresh()
        except Exception:
            pass
        for page in (self.download, self.content, self.online, self.skin):
            try:
                if hasattr(page, "reload"):
                    page.reload()
                else:
                    page.refresh()
            except Exception:
                pass

    # ---------- 页面切换 ----------''')

p.write_text(s, "utf-8")
print("ITEMS ok:", '("资源", "pack")' in s and '("模组", "mods")' not in s)
print("pages ok:", "self.content = ContentPage(self)" in s)
print("goto ok:", "elif index == 6" not in s and "elif index == 5:" in s)
print("refresh_all:", "def refresh_all" in s)