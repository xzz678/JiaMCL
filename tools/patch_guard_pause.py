import io

# 先把 music.py 的「静音挂起」回退成 stop()
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music.py"
src = io.open(p, encoding="utf-8").read()
old = '''        if self.player is not None:
            try:
                # 不 stop()：stop 会拆掉本地播放器的音频流，
                # 个别机器上会让新开的在线流跟着掉进暂停。
                self.player.pause()
                if self.audio is not None:
                    self.audio.setMuted(True)
            except Exception:
                pass
'''
new = '''        if self.player is not None:
            try:
                self.player.stop()
            except Exception:
                pass
'''
if old in src:
    src = src.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(src)
    print("music.py reverted")

# music_native：防误暂停守卫
q = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\music_native.py"
src = io.open(q, encoding="utf-8").read()

old = '''    def toggle_play(self):
        if self.player is None:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()
'''
new = '''    def toggle_play(self):
        if self.player is None:
            return
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self._user_paused = True
            self.player.pause()
        else:
            self._user_paused = False
            self.player.play()
'''
assert old in src
src = src.replace(old, new)

old = '''    def _sync_button(self):
        playing = (self.player is not None
                   and self.player.playbackState() == QMediaPlayer.PlayingState)
        self.play_btn.setIcon(make_icon("pause" if playing else "play", PRIMARY_DARK, 16))
'''
new = '''    def _sync_button(self):
        playing = (self.player is not None
                   and self.player.playbackState() == QMediaPlayer.PlayingState)
        self.play_btn.setIcon(make_icon("pause" if playing else "play", PRIMARY_DARK, 16))
        # 兜底：没经过用户操作却自己变成暂停（个别机器上音频设备切换会这样），
        # 半秒后自动续播，避免"播三秒就停"。
        if (not playing and self.player is not None
                and not getattr(self, "_user_paused", False)
                and self.player.playbackState() == QMediaPlayer.PausedState):
            pos = self.player.position()
            dur = self.player.duration()
            if pos > 0 and (dur <= 0 or pos < dur - 1500):
                from PySide6.QtCore import QTimer as _QT

                _QT.singleShot(400, self._auto_resume)

    def _auto_resume(self):
        if self.player is None or getattr(self, "_user_paused", False):
            return
        if self.player.playbackState() == QMediaPlayer.PausedState:
            self.player.play()
'''
assert old in src
src = src.replace(old, new)

old = '''            self.player = QMediaPlayer(self)'''
new = '''            self._user_paused = False
            self.player = QMediaPlayer(self)'''
if old in src and "_user_paused = False" not in src:
    src = src.replace(old, new, 1)
io.open(q, "w", encoding="utf-8", newline="\n").write(src)
print("music_native guarded")
