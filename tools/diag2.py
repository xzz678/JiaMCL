import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QFrame
app=QApplication([])
def probe(css, label):
    w=QWidget(); w.resize(200,120); w.setStyleSheet("background:#FFE4F0;")
    l=QVBoxLayout(w); f=QFrame(); f.setObjectName("Card"); l.addWidget(f)
    f.setStyleSheet(css)
    w.show(); app.processEvents()
    print(label, w.grab().toImage().pixelColor(100,60).name())
probe("#Card{background:#FFFFFF;}", "id-sel")
probe("QFrame#Card{background:#FFFFFF;}", "frame+id")
probe("QFrame{background:#FFFFFF;}", "frame-type")
probe("background:#FFFFFF;", "plain")
