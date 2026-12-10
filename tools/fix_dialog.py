import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\gamedir_dialog.py")
s = p.read_text("utf-8")
old = '''        self.chosen = info["path"]
        gamedir.remember(info["path"])
        self._fill()'''
new = '''        self.chosen = info["path"]
        gamedir.remember(info["path"])
        self.accept()'''
print("hit", s.count(old))
p.write_text(s.replace(old, new), "utf-8")