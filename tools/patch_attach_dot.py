import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\main_window.py"
src = io.open(p, encoding="utf-8").read()

old = '''        self.music = MusicDot(self)
        self.music.hide()
        self._place_music()
'''
new = '''        self.music = MusicDot(self)
        self.music.hide()
        self._place_music()
        # 在线音乐接到浮标：进度环 / 左键暂停 / 右键下一首共用
        try:
            self.music.attach_online(self.music_page)
        except Exception:
            pass
'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("main_window patched")
