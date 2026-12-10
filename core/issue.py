"""应用内议题（GitHub Issue）提交：拼装报告、自动脱敏、生成提交链接。

纯逻辑模块，不 import PySide6；界面在 ui/issue_dialog.py。
产出的是一份「可直接粘贴进 GitHub 议题表单」的纯文本报告，
配合 .github/ISSUE_TEMPLATE/ 的字段顺序排布。
"""
import platform
import re
from datetime import datetime

from . import accounts
from .config import VERSION

REPO_URL = "https://github.com/xzz678/JiaMCL"
NEW_ISSUE_URL = REPO_URL + "/issues/new"

# 与 .github/ISSUE_TEMPLATE/ 里的表单一一对应
TEMPLATES = {"bug": "bug_report.yml", "suggestion": "feature_request.yml"}

LOG_TAIL_LINES = 60        # 随报告附带的日志行数
LOG_TAIL_MAX_CHARS = 4000  # 日志片段字符上限，避免议题超长被截断
REPORT_MAX_CHARS = 6000

_ACCOUNT_TYPES = {
    "offline": "离线登录",
    "msa": "微软正版登录",
    "authlib": "authlib-injector 第三方登录",
}

# 日志里常见的凭据形态，出现一律替换成 [已脱敏]
_SECRETS = [
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)\bbearer\s+\S+"),
    re.compile(r"(?i)\baccess[_-]?token[\"']?\s*[:=]\s*\S+"),
    re.compile(r"(?i)(?:^|\s)--access[_-]?token\s+\S+"),
    re.compile(
        r"(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|refresh[_-]?token|session[_-]?id)"
        r"[\"']?\s*[:=]\s*\S+"),
    re.compile(r'(?i)"(?:accessToken|refreshToken|sessionId|clientToken)"\s*:\s*"[^"]+"'),
    re.compile(r"(?i)^\s*(?:set-)?cookie\s*:.*$", re.M),
    re.compile(r"(?i)\bsession(?:\s*[-_]?\s*id)?\s*[:=]\s*\S+"),
]

# 路径里的用户名（C:\Users\xxx、/home/xxx、/Users/xxx），可选隐藏
_WIN_USER_DIR = re.compile(r"([A-Za-z]):\\Users\\[^\\/:*?\"<>|\s]+")
_UNIX_USER_DIR = re.compile(r"(/(?:home|Users))/[^/\s]+")


def scrub(text: str, hide_user: bool = True) -> str:
    """把日志片段里的令牌、口令、用户名路径打码。"""
    if not text:
        return ""
    out = text
    for pat in _SECRETS:
        out = pat.sub("[已脱敏]", out)
    if hide_user:
        out = _WIN_USER_DIR.sub(r"\1:\\Users\\<用户名>", out)
        out = _UNIX_USER_DIR.sub(r"\1/<用户名>", out)
    return out


def os_line() -> str:
    """人话版系统版本，例如 Windows 11（build 22631）。"""
    try:
        sysname = platform.system()
        if sysname == "Windows":
            build = platform.version().split(".")[-1]
            try:
                rel = "11" if int(build) >= 22000 else platform.release()
            except ValueError:
                rel = platform.release()
            return f"Windows {rel}（build {build}）"
        if sysname == "Darwin":
            return "macOS " + (platform.mac_ver()[0] or platform.release())
        return platform.platform()
    except Exception:
        return platform.system() or "未知"


def account_line() -> str:
    """当前账号的登录方式，不包含任何账号名或令牌。"""
    try:
        acc = accounts.current() or {}
    except Exception:
        acc = {}
    if not acc:
        return "未登录"
    return _ACCOUNT_TYPES.get(acc.get("type") or "", "其他登录方式")


def env_lines() -> list:
    """环境信息（键值对），与议题表单前几个字段对应。"""
    return [
        ("启动器版本", VERSION),
        ("系统版本", os_line()),
        ("账号类型", account_line()),
        ("提交时间", datetime.now().strftime("%Y-%m-%d %H:%M")),
    ]


def log_tail(game_dir=None) -> str:
    """logs/latest.log 尾部片段，读不到返回空串。"""
    from .crash import latest_log

    try:
        return latest_log(game_dir, lines=LOG_TAIL_LINES)[-LOG_TAIL_MAX_CHARS:]
    except Exception:
        return ""


def build_report(kind: str = "bug", desc: str = "", steps: str = "",
                 with_env: bool = True, with_log: bool = True,
                 crash_items=None, game_dir=None, hide_user: bool = True) -> str:
    """拼装可粘贴的报告文本。

    kind: "bug" / "suggestion"
    crash_items: crash.summarize()["items"]，形如 [(标题, 建议), ...]
    """
    parts = []

    if with_env:
        parts.append("\n".join(f"【{k}】{v}" for k, v in env_lines()))

    items = list(crash_items or [])
    if desc and desc.strip():
        parts.append("【问题现象】\n" + desc.strip())
    elif items:
        lines = ["【问题现象】", "启动失败，崩溃弹窗自动分析结果："]
        lines += [f"- {t}：{d}" for t, d in items]
        parts.append("\n".join(lines))
    elif kind == "bug":
        parts.append("【问题现象】\n（未填写）")

    if steps and steps.strip():
        parts.append("【复现步骤】\n" + steps.strip())

    if with_log:
        tail = scrub(log_tail(game_dir), hide_user)
        if tail:
            parts.append("【日志尾部（已自动脱敏，最新在下）】\n```text\n" + tail + "\n```")
        elif items:
            parts.append("【日志尾部】没读到 logs/latest.log，"
                         "请在 %APPDATA%\\JiaMCL\\logs\\ 找到日志后手动附上")

    report = "\n\n".join(p for p in parts if p).strip()
    if len(report) > REPORT_MAX_CHARS:
        report = report[:REPORT_MAX_CHARS] + "\n…（内容过长，已截断）"
    return report


def template_url(kind: str = "bug") -> str:
    """对应模板的 GitHub 新议题页。"""
    tpl = TEMPLATES.get(kind, TEMPLATES["bug"])
    return f"{NEW_ISSUE_URL}?template={tpl}"
