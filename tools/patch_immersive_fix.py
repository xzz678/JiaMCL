import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\immersive.py"
src = io.open(p, encoding="utf-8").read()
src = src.replace('''from . import theme as _theme''',
                  '''try:
    from PySide6.QtMultimedia import QMediaPlayer
except Exception:
    QMediaPlayer = None

from . import theme as _theme''')
old = '''        playing = pl.playbackState() == pl.PlayingState'''
new = '''        playing = QMediaPlayer is not None and pl.playbackState() == QMediaPlayer.PlayingState'''
assert old in src
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("immersive fixed")
