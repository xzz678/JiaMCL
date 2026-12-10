import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel
from ui.theme import QSS, Card
app=QApplication([])
app.setStyleSheet(QSS)
w=QWidget(); w.resize(300,200); w.setStyleSheet("background:#FFE4F0;")
l=QVBoxLayout(w); c=Card(shadow=False); l.addWidget(c)
c.setLayout(QVBoxLayout()); c.layout().addWidget(QLabel("hi"))
w.show(); app.processEvents()
img=w.grab().toImage()
print("inside card:", img.pixelColor(150,100).name())
print("objectname:", c.objectName(), "| has style:", bool(c.styleSheet()))
