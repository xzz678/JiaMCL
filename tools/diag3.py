import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout
from ui.theme import QSS, Card
app=QApplication([])
def probe(css, label):
    app.setStyleSheet(css)
    w=QWidget(); w.resize(200,120); w.setStyleSheet("background:#FFE4F0;")
    l=QVBoxLayout(w); c=Card(shadow=False); l.addWidget(c)
    w.show(); app.processEvents()
    print(label, w.grab().toImage().pixelColor(100,60).name())
    w.deleteLater()
probe("#Card{background:#FFFFFF;}", "app-minimal")
probe(QSS, "app-full")
print("len", len(QSS))
