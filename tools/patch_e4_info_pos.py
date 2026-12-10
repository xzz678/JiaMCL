from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "ui" / "pages_extra.py"
t = P.read_text("utf-8")

old = '''        self.e4_info = label("", "MutedSm")
        self.e4_info.setWordWrap(True)
        self.e4_info.setMinimumHeight(38)
        ev.addWidget(self.e4_info)

'''
assert old in t
t = t.replace(old, "", 1)

anchor = '''        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)
'''
new = '''        self.e4_ver.currentIndexChanged.connect(self._on_e4_pick)
        ev.addLayout(e4row)

        self.e4_info = label("", "MutedSm")
        self.e4_info.setWordWrap(True)
        self.e4_info.setMinimumHeight(38)
        ev.addWidget(self.e4_info)
'''
assert anchor in t
t = t.replace(anchor, new, 1)
P.write_text(t, "utf-8")
print("info label moved below selector row")
