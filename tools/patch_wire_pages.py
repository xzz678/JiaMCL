import re, pathlib
root = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")

# ---- pages_extra: 修正方法名
p = root / "ui/pages_extra.py"
s = p.read_text("utf-8")
s = s.replace("setText_initial", "setText_initial")
s = s.replace("self.avatar.setText_initial", "self.avatar.setText_initial")
s = re.sub(r"self\.avatar\.set_?[Tt]ext_initial", "self.avatar.setText_initial", s)
p.write_text(s, "utf-8")
print("avatar call:", "setText_initial" in s)

# ---- theme: 让 pages_extra 也参与换肤
t = root / "ui/theme.py"
ts = t.read_text("utf-8")
if "ui.pages_extra" not in ts:
    ts = ts.replace('for mod_name in ("ui.pages", "ui.main_window", "ui.msa_dialog"):',
                    'for mod_name in ("ui.pages", "ui.pages_extra", "ui.main_window", "ui.msa_dialog"):')
    t.write_text(ts, "utf-8")
print("theme list:", "ui.pages_extra" in ts)

# ---- main_window
m = root / "ui/main_window.py"
ms = m.read_text("utf-8")

ms, n1 = re.subn(r"from \.pages import [^\n]*\n",
                 "from .pages import DownloadPage, HomePage, JavaPage, ModsPage, SettingsPage\n"
                 "from .pages_extra import ContentPage, OnlinePage, SkinPage\n",
                 ms, count=1)
print("import:", n1)

ms, n2 = re.subn(r"ITEMS = \[[\s\S]*?\]\n",
                 '    ITEMS = [("启动", "play"), ("版本", "download"), ("模组", "mods"),\n'
                 '             ("资源", "pack"), ("联机", "globe"), ("皮肤", "user"),\n'
                 '             ("Java", "java"), ("设置", "settings")]\n',
                 ms, count=1)
print("items:", n2)

old_pages = re.search(r"        self\.home = HomePage\(self\)[\s\S]*?self\.stack\.addWidget\(page\)\n", ms)
if old_pages:
    new_pages = '''        self.home = HomePage(self)
        self.download = DownloadPage(self)
        self.mods = ModsPage(self)
        self.content = ContentPage(self)
        self.online = OnlinePage(self)
        self.skin = SkinPage(self)
        self.java_page = JavaPage(self)
        self.settings = SettingsPage(self)
        for page in (self.home, self.download, self.mods, self.content,
                     self.online, self.skin, self.java_page, self.settings):
            self.stack.addWidget(page)
'''
    ms = ms[:old_pages.start()] + new_pages + ms[old_pages.end():]
    print("pages: ok")
else:
    print("pages: MISS")

old_goto = re.search(r"        if index == 0:\n[\s\S]*?self\.java_page\.refresh\(\)\n", ms)
if old_goto:
    new_goto = '''        if index == 0:
            self.home.refresh()
        elif index == 1:
            if not self.manifest:
                self.ensure_manifest(lambda _: self.download.rebuild())
        elif index == 2:
            if not self.mods._loaded_versions:
                self.mods._fill_versions()
        elif index == 3:
            self.content.refresh()
        elif index == 4:
            self.online.refresh()
        elif index == 5:
            self.skin.refresh()
        elif index == 6:
            self.java_page.refresh()
'''
    ms = ms[:old_goto.start()] + new_goto + ms[old_goto.end():]
    print("goto: ok")
else:
    print("goto: MISS")

m.write_text(ms, "utf-8")