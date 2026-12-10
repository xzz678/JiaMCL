import io
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages_extra.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace(
    "                               QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)",
    "                               QHBoxLayout, QLabel, QLineEdit, QPushButton,\n"
    "                               QScrollArea, QSizePolicy, QStackedWidget,\n"
    "                               QVBoxLayout, QWidget)", 1)

# 下拉框宽度收一收，避免把按钮挤出去
s = s.replace("        self.source_combo.setMinimumHeight(32)\n",
              "        self.source_combo.setMinimumHeight(32)\n"
              "        self.source_combo.setFixedWidth(150)\n", 1)
s = s.replace("        self.cat_combo.setMinimumHeight(32)\n",
              "        self.cat_combo.setMinimumHeight(32)\n"
              "        self.cat_combo.setFixedWidth(150)\n", 1)
s = s.replace("        self.mc_combo.setEditable(True)\n",
              "        self.mc_combo.setEditable(True)\n"
              "        self.mc_combo.setFixedWidth(230)\n", 1)

# 标题限宽、简介可压缩，保证右侧「安装」按钮永远可见
old_t = "        row1.addWidget(label(title[:40], \"H3\"))\n"
assert old_t in s
s = s.replace(old_t,
              "        t_lbl = label(title[:40], \"H3\")\n"
              "        t_lbl.setMaximumWidth(430)\n"
              "        row1.addWidget(t_lbl)\n", 1)

old_d = "        mid.addWidget(label(desc or \"（没有简介）\", \"MutedSm\"))\n"
assert old_d in s
s = s.replace(old_d,
              "        d_lbl = label(desc or \"（没有简介）\", \"MutedSm\")\n"
              "        d_lbl.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)\n"
              "        mid.addWidget(d_lbl)\n", 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("row fixes ok")
