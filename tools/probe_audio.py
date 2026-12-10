import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["QT_QPA_PLATFORM"] = "windows"

from PySide6.QtCore import QCoreApplication, Qt, QTimer  # noqa: E402
QCoreApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)

from PySide6.QtWidgets import QApplication  # noqa: E402
import PySide6.QtWebEngineWidgets  # noqa: F401,E402
from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: E402
from PySide6.QtCore import QUrl  # noqa: E402

app = QApplication(sys.argv)
v = QWebEngineView()
v.resize(300, 200)
v.show()

JS = """
(function(){
  var a = document.createElement('audio');
  return [a.canPlayType('audio/mpeg'),
          a.canPlayType('audio/mp4; codecs="mp4a.40.2"'),
          a.canPlayType('audio/ogg; codecs="vorbis"'),
          a.canPlayType('audio/wav')].join(' | ');
})();
"""


def done(res):
    print("codecs:", res)
    app.quit()


v.loadFinished.connect(lambda ok: v.page().runJavaScript(JS, done))
v.setHtml("<html><body>probe</body></html>")
QTimer.singleShot(15000, app.quit)
app.exec()
