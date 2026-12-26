"""后台任务：把耗时操作丢到线程池，用信号回主线程更新 UI。"""
import traceback

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal


class JobSignals(QObject):
    log = Signal(str)
    progress = Signal(int, str)
    done = Signal(object)
    error = Signal(str)
    exited = Signal(int)


class Job(QRunnable):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.signals = JobSignals()
        self.setAutoDelete(True)

    def run(self):
        try:
            result = self.fn(self.signals)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            msg = str(e) or e.__class__.__name__
            self.signals.error.emit(msg)
        else:
            try:
                self.signals.done.emit(result)
            except RuntimeError:
                pass


_ALIVE = set()

# 封面下载会一次排几百个任务（例如 300 首「我喜欢」）。单独放一个低并发
# 线程池，避免把全局线程池占满后把播放取地址、下载等关键任务堵在队尾。
COVER_POOL = QThreadPool()
COVER_POOL.setMaxThreadCount(3)
# 音乐搜索 / 歌单同步 / 播放地址 / 缓存下载专用，避免被其他页面的任务拖慢。
MEDIA_POOL = QThreadPool()
MEDIA_POOL.setMaxThreadCount(2)
# 安装、下载任务独立执行，允许同时进行多个下载卡片。
DOWNLOAD_POOL = QThreadPool()
DOWNLOAD_POOL.setMaxThreadCount(4)
# 资源搜索图标：数量可能很多，单独限流，不能把导出 / 启动等关键任务挤到队尾。
ICON_POOL = QThreadPool()
ICON_POOL.setMaxThreadCount(4)


def run_job(fn, pool=None) -> Job:
    job = Job(fn)
    _ALIVE.add(job)

    def _release(*_a):
        # 等本次信号派发结束再放手，否则最后一个引用被清掉会把信号槽一起销毁
        QTimer.singleShot(0, lambda: _ALIVE.discard(job))

    job.signals.done.connect(_release)
    job.signals.error.connect(_release)
    (pool or QThreadPool.globalInstance()).start(job)
    return job


def progress_to(signals):
    def cb(pct, text=""):
        try:
            signals.progress.emit(int(max(0.0, min(1.0, pct)) * 100), text)
        except Exception:
            pass
    return cb


def log_to(signals):
    def cb(msg):
        try:
            signals.log.emit(str(msg))
        except Exception:
            pass
    return cb