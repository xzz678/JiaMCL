import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QUrl  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer  # noqa: E402

from core.qqmusic import QQMusic  # noqa: E402

app = QApplication(sys.argv)

qq = QQMusic()
rows = qq.search("起风了", 10)
free = [r for r in rows if not r["vip"]]
url = qq.song_url(free[0]["mid"])
print("url ok", bool(url))

pa = QMediaPlayer()
oa = QAudioOutput()
pa.setAudioOutput(oa)
pa.setSource(QUrl.fromLocalFile(r"C:/JiaMC音乐/I Do-周杰伦.mp3"))
pa.play()

pb = QMediaPlayer()
ob = QAudioOutput()
pb.setAudioOutput(ob)
pb.setSource(QUrl(url))
pb.play()

for i in range(8):
    for _ in range(10):
        app.processEvents()
        time.sleep(0.1)
    if i == 1:
        pa.stop()
        print("stopped A")
    print(i, "A", pa.playbackState(), "B", pb.playbackState(), pb.position())
