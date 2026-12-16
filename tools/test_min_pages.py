"""极简窗口四页（启动/下载/设置/工具）切换自检。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("JIAMCL_OFFSCREEN", "1")

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from ui.main_window import MainWindow  # noqa: E402

win = MainWindow()
win.resize(1280, 720)
win.show()
win.set_minimal(True)
page = win.minimal
out = []
for i, name in enumerate(["启动", "下载", "设置", "工具"]):
    try:
        page.show_page(i)
        w = page.stack.currentWidget()
        out.append(f"{name}: {type(w).__name__} children={len(w.findChildren(object))}")
        page.grab().save(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                      f"min_page_{i}.png"))
    except Exception as e:  # noqa: BLE001
        out.append(f"{name}: ERROR {e!r}")
page.show_page(0)
print("\n".join(out))
