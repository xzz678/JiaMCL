"""从 CHANGELOG.md 提取指定版本章节，生成 GitHub Release 正文。

用法：python tools/ci_release_notes.py <version> [--out release_notes.md] [--require]

- 找得到章节：正文 = 章节内容 + 固定的签名/校验说明
- 找不到章节：--require 时退出码 2（发布流程里用它挡住漏写 CHANGELOG 的标签）；
  不带 --require 时仍写文件，但只有固定说明，且退出码 0
- 不带 --out 时把正文打到 stdout（本地预览用）
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def extract_section(text: str, ver: str) -> str:
    pat = rf"(?ms)^## \[{re.escape(ver)}\][^\n]*\n(.*?)(?=^## \[|\Z)"
    m = re.search(pat, text)
    if not m:
        return ""
    return m.group(1).strip()


def footer(ver: str) -> str:
    exe = f"JiaMCL-{ver}.exe"
    return "\n".join([
        "---",
        f"本产物由 GitHub Actions 云端构建，已用固定证书签名（SHA256）。",
        "自签名证书未经公共 CA 信任，首次运行 Windows 可能提示「未知发布者」，属预期行为。",
        f"安装前可用 `certutil -hashfile {exe} SHA256` 与附件 `{exe}.sha256` 核对。",
    ])


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    ver = args[0]
    out = args[args.index("--out") + 1] if "--out" in args else ""
    require = "--require" in args

    text = (ROOT / "CHANGELOG.md").read_text("utf-8")
    notes = extract_section(text, ver)
    body = (notes + "\n\n" + footer(ver)).strip() + "\n"

    if not notes and require:
        print(f"FAIL: CHANGELOG.md 里没有 [{ver}] 的章节，发版前先补文档", file=sys.stderr)
        return 2

    if out:
        Path(out).write_text(body, encoding="utf-8")
        print(f"已写 {out}（{len(body)} 字符，章节{'有' if notes else '缺失，仅固定说明'}）")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
