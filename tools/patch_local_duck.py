import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music.py"
src = io.open(p, encoding="utf-8").read()

old = '''    def on_online_start(self):
        """在线歌开始播：本地音乐立刻停，浮标亮起来显示在线进度。"""
        if self.player is not None:
            try:
                self.player.stop()
            except Exception:
                pass
'''
new = '''    def on_online_start(self):
        """在线歌开始播：本地音乐让位（静音挂起，不拆音频流），浮标显示在线进度。"""
        if self.player is not None:
            try:
                # 不 stop()：stop 会拆掉本地播放器的音频流，
                # 个别机器上会让新开的在线流跟着掉进暂停。
                self.player.pause()
                if self.audio is not None:
                    self.audio.setMuted(True)
            except Exception:
                pass
'''
assert old in src
src = src.replace(old, new)

old = '''        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self._volume()'''
new = '''        self.player.setSource(QUrl.fromLocalFile(path))
        if self.audio is not None:
            self.audio.setMuted(False)
        self.player.play()
        self._volume()'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("music.py patched")
