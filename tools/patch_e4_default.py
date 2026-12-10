from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")

old = '''        if idx < 0:
            idx = 0
        self.e4_ver.setCurrentIndex(idx)'''
new = '''        if idx < 0:
            cur_ver = str(cur.get("version") or "").strip()
            for i, v in enumerate(vs):
                if cur_ver and v["mc"] == cur_ver:
                    idx = i
                    break
        if idx < 0:
            for i, v in enumerate(vs):
                if v["loader"]:
                    idx = i
                    break
        if idx < 0:
            idx = 0
        self.e4_ver.setCurrentIndex(idx)'''
assert old in t
t = t.replace(old, new, 1)
P.write_text(t, "utf-8")
print("default selection improved")
