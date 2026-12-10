import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\main_window.py")
s = p.read_text("utf-8")
bad = '''class Sidebar(QWidget):
        ITEMS = [("启动", "play"), ("版本", "download"), ("模组", "mods"),
             ("资源", "pack"), ("联机", "globe"), ("皮肤", "user"),
             ("Java", "java"), ("设置", "settings")]'''
good = '''class Sidebar(QWidget):
    ITEMS = [("启动", "play"), ("版本", "download"), ("模组", "mods"),
             ("资源", "pack"), ("联机", "globe"), ("皮肤", "user"),
             ("Java", "java"), ("设置", "settings")]'''
print("hit", s.count(bad))
s = s.replace(bad, good)
p.write_text(s, "utf-8")