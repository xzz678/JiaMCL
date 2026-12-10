import sys
import time

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

app = QApplication(sys.argv)
p = QMediaPlayer()
a = QAudioOutput()
p.setAudioOutput(a)


def s(v):
    print("  status->", v)


p.mediaStatusChanged.connect(s)
p.setSource(QUrl.fromLocalFile(r"C:\JiaMC音乐\I Do-周杰伦.mp3"))
p.play()
for _ in range(20):
    app.processEvents()
    time.sleep(0.05)
print("state", p.playbackState())
print("--- stop() ---")
p.stop()
for _ in range(20):
    app.processEvents()
    time.sleep(0.05)
print("done")
