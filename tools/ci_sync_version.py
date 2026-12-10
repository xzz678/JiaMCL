"""发布后同步 server/version.json，让老用户收到更新提示。

用法：python tools/ci_sync_version.py <version> <download-url>

- version / url 直接写入
- notes 取 CHANGELOG 对应章节（去 markdown 标记后的纯文本）；没有该章节时
  保留原 notes（多半是上一版的说明，人工核对后可再改）
- force 保持原值不动
改完只是写文件，提交与推送由 CI 里的 git 步骤完成。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def section_text(ver: str) -> str:
    text = (ROOT / "CHANGELOG.md").read_text("utf-8")
    pat = rf"(?ms)^## \[{re.escape(ver)}\][^\n]*\n(.*?)(?=^## \[|\Z)"
    m = re.search(pat, text)
    if not m:
        return ""
    lines = []
    for raw in m.group(1).splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "---", ">")):
            continue  # 章节小标题、分隔线、引用块不进更新提示
        line = re.sub(r"^[-*]\s+", "· ", line)          # 列表符号
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)  # 加粗
        line = re.sub(r"`([^`]+)`", r"\1", line)        # 行内代码
        lines.append(line)
    return "\n".join(lines[:8])  # 更新提示别太长


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    ver, url = sys.argv[1], sys.argv[2]

    p = ROOT / "server" / "version.json"
    data = json.loads(p.read_text("utf-8"))
    old_version = data.get("version")

    data["version"] = ver
    data["url"] = url
    notes = section_text(ver)
    if notes:
        data["notes"] = notes
    elif old_version != ver:
        data["notes"] = f"{ver} 已发布，详见 CHANGELOG（这次没写版本章节，发布前记得补）。"

    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"server/version.json 已更新到 {ver}（notes {'取自 CHANGELOG' if notes else '保持原样'}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
