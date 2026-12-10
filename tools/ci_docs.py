"""CI 文档与编码检查。

用法：python tools/ci_docs.py [--strict]

检查项：
  1. 仓库内 .py / .md / .json 全部能按 UTF-8 解码（历史上出过 GBK 乱码事故）
  2. server/version.json 是合法 JSON 且字段齐全
  3. CHANGELOG.md 里有当前 VERSION 的章节（--strict 时缺失即失败，日常仅警告）
  4. 根目录说明文档里的仓库内相对链接指向存在的文件
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "dist", "build", "__pycache__", "node_modules"}
LINK_DOCS = ["README.md", "README-mac.md", "CHANGELOG.md", "HANDOVER.md",
             "CONTRIBUTING.md", "THIRD_PARTY_LICENSES.md", "server/README.md"]
VERSION_RE = re.compile(r'^VERSION\s*=\s*"([^"]+)"', re.M)


def read_version() -> str:
    src = (ROOT / "core" / "config.py").read_text("utf-8")
    m = VERSION_RE.search(src)
    if not m:
        sys.exit("FAIL: core/config.py 里找不到 VERSION")
    return m.group(1)


def check_utf8(warn: list, fail: list) -> None:
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".py", ".md", ".json"):
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        try:
            p.read_text("utf-8")
        except UnicodeDecodeError as e:
            fail.append(f"不是合法 UTF-8：{p.relative_to(ROOT)}（{e}）")


def check_version_json(warn: list, fail: list) -> None:
    p = ROOT / "server" / "version.json"
    try:
        data = json.loads(p.read_text("utf-8"))
    except Exception as e:
        fail.append(f"server/version.json 解析失败：{e}")
        return
    for key in ("version", "notes", "url", "force"):
        if key not in data:
            fail.append(f"server/version.json 缺字段：{key}")


def check_changelog(ver: str, strict: bool, warn: list, fail: list) -> None:
    text = (ROOT / "CHANGELOG.md").read_text("utf-8")
    if re.search(rf"(?m)^## \[{re.escape(ver)}\]", text):
        return
    msg = f"CHANGELOG.md 里没有 [{ver}] 的版本章节"
    if strict:
        fail.append(msg + "（发布前必须补）")
    else:
        warn.append(msg + "（发布前要补）")


def check_links(warn: list, fail: list) -> None:
    """只查仓库内相对链接，外链与锚点跳过。"""
    link_re = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    for name in LINK_DOCS:
        p = ROOT / name
        if not p.exists():
            fail.append(f"缺少文档：{name}")
            continue
        base = p.parent
        for target in link_re.findall(p.read_text("utf-8")):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = urllib.parse.unquote(target.split("#", 1)[0])
            if not path:
                continue
            if not (base / path).exists():
                fail.append(f"{name} 里的链接指向不存在的文件：{target}")


def main() -> int:
    strict = "--strict" in sys.argv
    warn: list = []
    fail: list = []
    ver = read_version()

    check_utf8(warn, fail)
    check_version_json(warn, fail)
    check_changelog(ver, strict, warn, fail)
    check_links(warn, fail)

    for w in warn:
        print(f"WARN: {w}")
    for f in fail:
        print(f"FAIL: {f}")
    print(f"版本号 {ver}；文档检查{'严格' if strict else '常规'}模式，"
          f"{len(warn)} 警告 / {len(fail)} 失败")
    return 1 if fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
