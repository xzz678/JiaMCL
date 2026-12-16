from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "minimal.py"
t = P.read_text("utf-8")

old = '''        tag = QLabel("极简")
        tag.setStyleSheet("color:#FFFFFF; font-size:10px; font-weight:700;"
                          "background:%s; border-radius:4px; padding:1px 5px;" % PRIMARY)
        nl.addWidget(tag)'''
new = '''        tag = QLabel("极简")
        tag.setFixedSize(38, 18)
        tag.setAlignment(Qt.AlignCenter)
        tag.setStyleSheet("color:#FFFFFF; font-size:10px; font-weight:700;"
                          "background:%s; border-radius:4px;" % PRIMARY)
        nl.addWidget(tag, 0, Qt.AlignVCenter)'''
assert old in t
t = t.replace(old, new, 1)

old2 = '''        brand.setFixedHeight(24)'''
new2 = '''        brand.setFixedHeight(26)'''
assert old2 in t
t = t.replace(old2, new2, 1)
P.write_text(t, "utf-8")
print("nav brand/tag tidied")
