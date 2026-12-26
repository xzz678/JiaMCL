"""JiaMCL 启动器入口。"""
import json
import os
import sys


def resource_path(rel: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def main():
    # --memory：提权子进程专用参数，跑完按释放量退出码返回，不进界面
    from core.memory import handle_memory_arg
    if handle_memory_arg():
        return

    # 整体界面缩小到 85%（窗口、字体、控件和弹窗一起缩放）。
    # 尊重外部显式设置的 QT_SCALE_FACTOR。
    os.environ.setdefault("QT_SCALE_FACTOR", "0.85")

    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication

    from core.plat import IS_MAC, ui_font_name

    if os.name == "nt":
        try:
            import ctypes
            # 高分屏按每屏 DPI 渲染，避免 exe 被系统拉伸变模糊
            try:
                ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
            except Exception:
                try:
                    ctypes.windll.shcore.SetProcessDpiAwareness(2)
                except Exception:
                    ctypes.windll.user32.SetProcessDPIAware()
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "JiaMCL.1.17.1"
            )
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("JiaMCL")
    app.setApplicationDisplayName("JiaMCL")
    font = QFont(ui_font_name())
    font.setPointSize(9 if not IS_MAC else 12)
    app.setFont(font)

    # 按配置恢复主题配色
    from ui import theme
    from core.config import cfg
    # PCL 的 ToolDownloadThread：配置里的线程数要在导入 core.net 前生效；
    # 显式设置 JIAMCL_DOWNLOAD_THREADS 时仍以环境变量为准。
    try:
        _threads = max(4, min(128, int(cfg.get("download_threads") or 64)))
        os.environ.setdefault("JIAMCL_DOWNLOAD_THREADS", str(_threads))
    except Exception:
        pass
    theme.set_theme(str(cfg.get("theme") or theme.DEFAULT_THEME))
    theme.set_glass(bool(cfg.get("glass")))
    app.setStyleSheet(theme.QSS)

    icon_name = "icon.icns" if IS_MAC else "icon.ico"
    icon_file = resource_path(os.path.join("assets", icon_name))
    if not os.path.exists(icon_file):
        icon_file = resource_path(os.path.join("assets", "icon.ico"))
    if os.path.exists(icon_file):
        app.setWindowIcon(QIcon(icon_file))

    from ui.main_window import MainWindow

    win = MainWindow()
    win.show()
    try:
        win.apply_visual_fx()
    except Exception:
        pass

    # 打包自检：设置 JIAMCL_AI_TEST=1 时自动打开 AI 页发一条消息，把结果写到临时日志
    if os.environ.get('JIAMCL_AI_TEST'):
        from PySide6.QtCore import QTimer

        log = os.path.join(os.environ.get('TEMP', '.'), 'jiamcl_ai_test.log')

        def _ai_self_test():
            try:
                from ui.ai_dialog import AIAssistantDialog
                d = AIAssistantDialog(win)
                d.show()
                d.input.setText('e')
                d.send()

                def _dump():
                    with open(log, 'a', encoding='utf-8') as f:
                        f.write('history=%r busy=%r\n' % (d.history, d.send_btn.text()))
                    app.quit()
                QTimer.singleShot(9000, _dump)
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('hook error: %r\n' % (e,))
                app.quit()

        QTimer.singleShot(1500, _ai_self_test)

    if os.environ.get('JIAMCL_MINIMAL_TEST'):
        from PySide6.QtCore import QTimer

        log = os.path.join(os.environ.get('TEMP', '.'), 'jiamcl_minimal_test.log')

        def _min_test():
            try:
                win.set_minimal(True)
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('open error: %r\n' % (e,))

        def _dump_min():
            try:
                mn = win.minimal
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('minimal=%r sidebar=%r stack=%r name=%r verify=%r '
                            'launch=%r versions=%d btn=%r\n'
                            % (mn.isVisible(), win.sidebar.isVisible(),
                               win.stack.isVisible(), mn.name_lb.text(),
                               mn.verify_lb.text(), mn.launch_tile.sub.text(),
                               len(mn.versions), mn.launch_tile.big.text()))
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('dump error: %r\n' % (e,))
            app.quit()

        QTimer.singleShot(1200, _min_test)
        QTimer.singleShot(6000, _dump_min)

    if os.environ.get('JIAMCL_QQ_PLAY_TEST'):
        from PySide6.QtCore import QTimer

        log = os.path.join(os.environ.get('TEMP', '.'), 'jiamcl_qq_play_test.log')
        qq_test_mode = str(os.environ.get('JIAMCL_QQ_PLAY_TEST') or '')

        def _qq_write(text):
            with open(log, 'a', encoding='utf-8') as f:
                f.write(text + '\n')

        def _qq_start():
            try:
                win.goto_page(4)
                pg = win.music_page
                pg._loading_recommend = True
                if getattr(pg, 'audio', None) is not None:
                    pg.audio.setVolume(0.0)
                pg.load_like()
                _qq_write('started')
            except Exception as e:  # noqa: BLE001
                _qq_write('start error: %r' % (e,))

        def _qq_play():
            try:
                pg = win.music_page
                _qq_write('mode=%r songs=%d hint=%r' % (
                    qq_test_mode, len(pg.songs), pg.hint.text()))
                pg.player.errorOccurred.connect(
                    lambda *a: _qq_write('player error=%r string=%r meta=%r' % (
                        pg.player.error(), pg.player.errorString(), pg.now_meta.text())))
                if qq_test_mode in ('local', 'localdot'):
                    from pathlib import Path
                    folder = Path(os.environ.get('APPDATA', '')) / 'JiaMCL' / 'qqmusic_cache'
                    files = sorted(p for p in folder.glob('*') if p.suffix.lower() in ('.m4a', '.mp3'))
                    if not files:
                        _qq_write('local test: no cache file')
                        return
                    _qq_write('local test: %s' % files[0].name)
                    if qq_test_mode == 'localdot':
                        win.music.on_online_start(pg)
                    pg._play_local(str(files[0]))
                else:
                    if qq_test_mode == 'nodot':
                        win.music.on_online_start = lambda *a, **k: None
                    if qq_test_mode == 'defer':
                        original_local = pg._play_local

                        def _deferred_local(chosen, n=None, _orig=original_local):
                            QTimer.singleShot(0, lambda: _orig(chosen, n))

                        pg._play_local = _deferred_local
                    pg.play_index(0)
            except Exception as e:  # noqa: BLE001
                _qq_write('play error: %r' % (e,))

        def _qq_dump():
            try:
                pg = win.music_page
                url = getattr(pg, '_current_url', '') or ''
                from urllib.parse import urlsplit
                parts = urlsplit(url)
                _qq_write('final now=%r meta=%r state=%r status=%r qerr=%r qstr=%r pos=%r '
                          'dur=%r fallback=%r url=%s://%s%s' % (
                              pg.now_title.text(), pg.now_meta.text(),
                              pg.player.playbackState(), pg.player.mediaStatus(),
                              pg.player.error(), pg.player.errorString(),
                              pg.player.position(), pg.player.duration(),
                              getattr(pg, '_local_fallback', None),
                              parts.scheme, parts.netloc, parts.path))
                cache = os.path.join(os.environ.get('APPDATA', ''), 'JiaMCL', 'qqmusic_cache')
                if os.path.isdir(cache):
                    _qq_write('cache=%r' % sorted(os.listdir(cache)))
            except Exception as e:  # noqa: BLE001
                _qq_write('dump error: %r' % (e,))
            app.quit()

        QTimer.singleShot(1500, _qq_start)
        QTimer.singleShot(9000, _qq_play)
        QTimer.singleShot(22000, _qq_dump)

    if os.environ.get('JIAMCL_NETEASE_TEST'):
        from PySide6.QtCore import QTimer

        log = os.path.join(os.environ.get('TEMP', '.'), 'jiamcl_netease_test.log')

        def _net_test():
            try:
                win.goto_page(4)
                win.music_hub.show_tab(1)
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('goto error: %r\n' % (e,))

        def _dump():
            try:
                pg = win.netease_page
                pg.load_like()
                btns = [b.text().strip() for b in pg.findChildren(type(pg.like_btn))]
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('logged_in=%r items=%r hint=%r immersive_ok=%r buttons=%r\n' % (
                        pg.qq.logged_in, pg.list_box.count(), pg.hint.text(),
                        pg.immersive is not None, btns))
            except Exception as e:  # noqa: BLE001
                with open(log, 'a', encoding='utf-8') as f:
                    f.write('dump error: %r\n' % (e,))
            app.quit()

        QTimer.singleShot(1500, _net_test)
        QTimer.singleShot(7000, _dump)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()



