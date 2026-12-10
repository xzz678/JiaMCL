from pathlib import Path

root = Path(__file__).resolve().parent.parent
p = root / "ui" / "main_window.py"
t = p.read_text("utf-8")

t = t.replace("from .pages import DownloadPage, HomePage, JavaPage, ModsPage, SettingsPage",
              "from .pages import DownloadPage, HomePage, ModsPage, SettingsPage", 1)

old = '''             ("联机", "globe"), ("皮肤", "user"), ("Java", "java"),
             ("设置", "settings")]'''
new = '''             ("联机", "globe"), ("皮肤", "user"), ("设置", "settings")]'''
assert old in t
t = t.replace(old, new, 1)

old = '''        self.java_page = JavaPage(self)
'''
assert old in t
t = t.replace(old, "", 1)

old = '''        for page in (self.home, self.instances, self.download, self.content,
                     self.music_hub, self.online, self.skin,
                     self.java_page, self.settings):'''
new = '''        for page in (self.home, self.instances, self.download, self.content,
                     self.music_hub, self.online, self.skin, self.settings):'''
assert old in t
t = t.replace(old, new, 1)

old = '''            elif page is self.java_page:
                self.java_page.refresh()
'''
assert old in t
t = t.replace(old, "", 1)

old = '''    AI_PAGES = {"首页": 0, "启动": 0, "实例": 1, "版本": 2, "下载": 2,
                "资源": 3, "模组": 3, "音乐": 4, "联机": 5, "皮肤": 6,
                "java": 7, "Java": 7, "设置": 8}'''
new = '''    AI_PAGES = {"首页": 0, "启动": 0, "实例": 1, "版本": 2, "下载": 2,
                "资源": 3, "模组": 3, "音乐": 4, "联机": 5, "皮肤": 6,
                "设置": 7}'''
assert old in t
t = t.replace(old, new, 1)

old = '''                "· 打开/切到某页（首页、实例、版本、资源、音乐、联机、皮肤、Java、设置）\\n"'''
new = '''                "· 打开/切到某页（首页、实例、版本、资源、音乐、联机、皮肤、设置）\\n"'''
assert old in t
t = t.replace(old, new, 1)

p.write_text(t, "utf-8")
print("java page removed")
