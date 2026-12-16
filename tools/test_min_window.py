"""离屏/真屏自检：极简模式是否变成了独立窗口，且主窗口能干净地回来（无残影）。"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                if "__file__" in globals() else os.getcwd())

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

LOG = os.path.join(os.environ.get("TEMP", "."), "jiamcl_minwin_test.log")


def w(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def main():
    from ui import theme
    from core.config import cfg

    app = QApplication(sys.argv)
    theme.set_theme(str(cfg.get("theme") or theme.DEFAULT_THEME))
    theme.set_glass(bool(cfg.get("glass")))
    app.setStyleSheet(theme.QSS)

    from ui.main_window import MainWindow

    win = MainWindow()
    win.show()
    state = {}

    def step_open():
        try:
            win.set_minimal(True)
            mw = win.min_win
            state["open"] = (mw is not None and mw.isVisible(),
                             win.isVisible(),
                             mw.page.name_lb.text() if mw else "",
                             mw.page.launch_tile.sub.text() if mw else "",
                             mw.windowTitle() if mw else "")
            w("open min=%r main_visible=%r name=%r ver=%r title=%r"
              % state["open"])
        except Exception:
            w("open error: " + traceback.format_exc())
        QTimer.singleShot(1500, step_close)

    def step_close():
        try:
            win.exit_minimal()
            QTimer.singleShot(600, step_check)
        except Exception:
            w("close error: " + traceback.format_exc())

    def step_check():
        try:
            main_visible = win.isVisible()
            min_visible = win.min_win.isVisible() if win.min_win else True
            sidebar = win.sidebar.isVisible()
            stack = win.stack.isVisible()
            flat = win.root.flat
            w("back main=%r min=%r sidebar=%r stack=%r flat=%r page=%s"
              % (main_visible, min_visible, sidebar, stack, flat,
                 type(win.stack.currentWidget()).__name__))
        except Exception:
            w("check error: " + traceback.format_exc())
        QTimer.singleShot(400, app.quit)

    QTimer.singleShot(900, step_open)
    app.exec()


if __name__ == "__main__":
    main()
