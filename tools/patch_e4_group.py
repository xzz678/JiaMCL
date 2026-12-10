from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 1. 分组改为「主加载器」，避免同一文件出现在多个组
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")
old = '''        groups = {}
        for f in files:
            for ld in (f.get("loaders") or ["?"]):
                groups.setdefault(ld, []).append(f)'''
new = '''        groups = {}
        for f in files:
            lds = [str(x).lower() for x in (f.get("loaders") or [])]
            ld = lds[0] if lds else "?"
            groups.setdefault(ld, []).append(f)'''
assert old in t
t = t.replace(old, new, 1)

old2 = '''                text = "%s ｜ MC %s ｜ %s" % (
                    f.get("version_number") or "-", self._fmt_mc(f.get("game_versions")),
                    f.get("date") or "")'''
new2 = '''                text = "%s ｜ MC %s ｜ %s ｜ %s" % (
                    f.get("version_number") or "-", self._fmt_mc(f.get("game_versions")),
                    "/".join(f.get("loaders") or []) or "-", f.get("date") or "")'''
assert old2 in t
t = t.replace(old2, new2, 1)
P.write_text(t, "utf-8")

# 2. 验证脚本：切到 1.21.1-fabric，看自动选择跟不跟
V = ROOT / "tools" / "verify_e4_modver.py"
s = V.read_text("utf-8")
old3 = '    print("auto pick:", ov.e4_mod_ver.currentText())'
new3 = ('    for i in range(ov.e4_ver.count()):\n'
        '        if ov.e4_ver.itemData(i)["name"] == "1.21.1-fabric":\n'
        '            ov.e4_ver.setCurrentIndex(i)\n'
        '    print("after switch:", ov.e4_mod_ver.currentText())')
assert old3 in s
V.write_text(s.replace(old3, new3, 1), "utf-8")
print("patched grouping + verify")
