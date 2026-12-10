import io
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages_extra.py"
s = io.open(p, encoding="utf-8").read()

start = s.index("        meta = QHBoxLayout()")
end = s.index("        btn = QPushButton(\"安装\")", start)
old = s[start:end]

new = '''        meta = QHBoxLayout()
        meta.setSpacing(12)
        vers = [v for v in (hit.get("versions") or []) if v][:2]
        if vers:
            meta.addWidget(self._meta("◎ " + " / ".join(vers)))
        meta.addWidget(self._meta("⤓ " + self._fmt_downloads(hit.get("downloads", 0))))
        when = self._ago(hit.get("updated"))
        if when:
            meta.addWidget(self._meta("↑ " + when))
        meta.addWidget(self._meta("☍ " + (hit.get("source") or "Modrinth")))
        meta.addStretch(1)
        mid.addLayout(meta)
        h.addLayout(mid, 1)

'''
s = s[:start] + new + s[end:]

# 追加 _meta 静态方法（放在 _fmt_downloads 前）
anchor = "    @staticmethod\n    def _fmt_downloads(n):"
assert anchor in s
s = s.replace(anchor,
              "    @staticmethod\n"
              "    def _meta(text):\n"
              "        lb = label(text, \"MutedSm\")\n"
              "        lb.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)\n"
              "        lb.setMinimumWidth(0)\n"
              "        return lb\n\n" + anchor, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("meta ok")
