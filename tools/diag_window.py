import ctypes
import ctypes.wintypes
import os
import sys

sys.path.insert(0, "D:/JiaMCL")
os.environ.setdefault("JIAMCL_MINIMAL_TEST", "1")

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow

app = QApplication(sys.argv)
w = MainWindow()
LOG = "D:/JiaMCL/diag_resize.log"
log = open(LOG, "w", encoding="utf-8")


def native():
    try:
        r = ctypes.wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(int(w.winId()), ctypes.byref(r))
        return f"native={r.right-r.left}x{r.bottom-r.top}"
    except Exception as e:
        return f"err {e}"


w.show()
app.processEvents()
log.write(f"qt={w.width()}x{w.height()} {native()}\n")
log.flush()
print("OK", w.width(), w.height(), native())
app.exec()
