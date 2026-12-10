import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "windows")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv[:1])
from ui import theme  # noqa: E402

app.setStyleSheet(theme.build_qss())
from ui.detail_dialog import ProjectDetailDialog  # noqa: E402
from core import mods  # noqa: E402

hits = mods.search("sodium", "1.21.4", "fabric", limit=1)["hits"]
dlg = ProjectDetailDialog(None, hits[0], "mod", "1.21.4", "fabric")
dlg.setAttribute(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.WA_DontShowOnScreen)
dlg.show()


def shot():
    out = Path(__file__).resolve().parent / "preview" / "detail.png"
    out.parent.mkdir(exist_ok=True)
    dlg.grab().save(str(out))
    print("saved", out)
    app.quit()


QTimer.singleShot(9000, shot)
app.exec()