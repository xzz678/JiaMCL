"""议题提交冒烟测试：python3 tools/test_issue.py，不依赖 PySide6。"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import issue  # noqa: E402


def main() -> int:
    fails = []

    # 1) 脱敏：token / bearer / accessToken / cookie / 用户名路径
    raw = "\n".join([
        "token=ghp_FAKE0000fakefakefakefake0000",
        "Authorization: Bearer abc.def.ghi",
        '--accessToken 7f3a...',
        "Set-Cookie: session=XYZ",
        '"accessToken": "abcdef1234567890"',
        "at C:\\Users\\xiaoming\\.minecraft\\logs",
        "at /home/xiaoming/.minecraft/logs",
    ])
    clean = issue.scrub(raw, hide_user=True)
    for bad in ("ghp_", "Bearer abc", "7f3a", "session=XYZ",
                "xiaoming", "abcdef1234567890"):
        if bad in clean:
            fails.append(f"scrub 漏掉了 {bad!r}")
    if "C:\\Users\\<用户名>" not in clean or "/home/<用户名>" not in clean:
        fails.append("用户名路径没有被替换")

    # 2) 报告拼装：环境 + 崩溃摘要 + 日志尾部
    tmp = Path(tempfile.mkdtemp())
    logdir = tmp / "logs"
    logdir.mkdir()
    (logdir / "latest.log").write_text(
        "\n".join(f"line {i} ghp_fakefaketokenfakefake1234" for i in range(200)),
        "utf-8")
    report = issue.build_report(
        kind="bug", desc="",
        crash_items=[("内存不够", "把「内存分配」调大")],
        game_dir=tmp)
    for need in ("【启动器版本】", "【系统版本】", "【问题现象】",
                 "- 内存不够", "【日志尾部", "```text", "[已脱敏]"):
        if need not in report:
            fails.append(f"报告缺少 {need!r}")
    if len(report) > issue.REPORT_MAX_CHARS + 20:
        fails.append("报告超长没有截断")

    # 3) 建议类型不带「问题现象（未填写）」
    sugg = issue.build_report(kind="suggestion", desc="想要多多开",
                              with_log=False, crash_items=None)
    if "想要多多开" not in sugg or "未填写" in sugg:
        fails.append("建议类报告排版不对")

    # 4) 链接
    if issue.template_url("bug") != issue.NEW_ISSUE_URL + "?template=bug_report.yml":
        fails.append("bug 模板链接不对")
    if "feature_request.yml" not in issue.template_url("suggestion"):
        fails.append("建议模板链接不对")

    if fails:
        print("FAIL")
        for f in fails:
            print(" -", f)
        return 1
    print("OK: scrub / build_report / template_url 全部通过")
    print("--- 报告示例 ---")
    print(report[:600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
