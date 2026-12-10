"""跨平台兼容层：数据目录、默认游戏目录、字体栈、用系统默认程序打开路径。"""
import os
import platform
import subprocess

IS_WIN = os.name == "nt"
IS_MAC = platform.system() == "Darwin"
IS_LINUX = (not IS_WIN) and (not IS_MAC)


def app_support_dir() -> str:
    """配置 / 实例 / 缓存放这儿（跟平台惯例走）。"""
    if IS_MAC:
        return os.path.expanduser("~/Library/Application Support")
    if IS_WIN:
        return os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming")
    return os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")


def home_minecraft_dir() -> str:
    """默认 .minecraft 位置。"""
    if IS_MAC:
        return os.path.expanduser("~/Library/Application Support/minecraft")
    if IS_WIN:
        return os.path.join(app_support_dir(), ".minecraft")
    return os.path.join(os.path.expanduser("~"), ".minecraft")


def font_stack_css() -> str:
    if IS_MAC:
        return ('"PingFang SC","Hiragino Sans GB","Helvetica Neue",'
                '"Songti SC",sans-serif')
    if IS_WIN:
        return '"Microsoft YaHei UI","Microsoft YaHei","Segoe UI",sans-serif'
    return '"Noto Sans CJK SC","Source Han Sans SC","WenQuanYi Micro Hei",sans-serif'


def mono_stack_css() -> str:
    if IS_MAC:
        return '"SF Mono","Menlo","PingFang SC",monospace'
    if IS_WIN:
        return '"Cascadia Mono","Consolas","Microsoft YaHei UI",monospace'
    return '"DejaVu Sans Mono","Noto Sans Mono",monospace'


def ui_font_name() -> str:
    if IS_MAC:
        return "PingFang SC"
    if IS_WIN:
        return "Microsoft YaHei UI"
    return "Noto Sans CJK SC"


def open_path(path) -> bool:
    """用系统默认程序打开文件或文件夹。"""
    path = str(path)
    try:
        if IS_WIN:
            os.startfile(path)  # noqa: S606
            return True
        cmd = ["open", path] if IS_MAC else ["xdg-open", path]
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False
