import os, sys
sys.path.insert(0, "D:/JiaMCL")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication(sys.argv)

class W(QWidget):
    def nativeEvent(self, eventType, message):
        print("EVENT", repr(eventType), "MSG type=", type(message), "repr=", repr(message))
        return super().nativeEvent(eventType, message)

w = W(); w.show(); app.processEvents()
print("nativeEvent probe done")
