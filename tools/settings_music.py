import io
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\ui\pages.py"
s = io.open(p, encoding="utf-8").read()

# 1) import QCheckBox
old_imp = ("from PySide6.QtWidgets import (QComboBox, QFileDialog, QFrame, QGridLayout,\n"
           "                               QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,")
new_imp = ("from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout,\n"
           "                               QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,")
assert old_imp in s
s = s.replace(old_imp, new_imp)

# 2) 插入音乐卡片
anchor = "        lay.addWidget(theme_card)\n"
assert anchor in s
s = s.replace(anchor, anchor + "        lay.addWidget(self._music_card())\n", 1)

# 3) 加方法
mark = "    def load_values(self):\n"
assert mark in s
music_method = '''    def _music_card(self):
        card = Card()
        mv = QVBoxLayout(card)
        mv.setContentsMargins(20, 18, 20, 20)
        mv.setSpacing(12)
        mv.addWidget(label("本地音乐", "H2"))
        mv.addWidget(label("开启后右下角出现一个圆形按钮：左键暂停 / 继续，右键下一首，可以拖着走。"
                          "支持 mp3 / flac / wav / ogg / m4a / aac / wma。", "MutedSm"))

        row = QHBoxLayout()
        row.addWidget(label("启用播放器", "Muted"))
        row.addStretch(1)
        self.music_chk = QCheckBox("开启")
        self.music_chk.setCursor(Qt.PointingHandCursor)
        row.addWidget(self.music_chk)
        mv.addLayout(row)

        drow = QHBoxLayout()
        drow.addWidget(label("音乐目录", "Muted"))
        self.music_dir = QLineEdit()
        self.music_dir.setPlaceholderText("留空则扫默认音乐文件夹")
        drow.addWidget(self.music_dir, 1)
        mb = QPushButton("浏览")
        mb.setObjectName("Ghost")
        mb.setCursor(Qt.PointingHandCursor)
        mb.clicked.connect(self.browse_music)
        drow.addWidget(mb)
        mv.addLayout(drow)

        vrow = QHBoxLayout()
        vrow.addWidget(label("音量", "Muted"))
        self.music_vol = QSlider(Qt.Horizontal)
        self.music_vol.setRange(0, 100)
        self.music_vol.setFixedWidth(220)
        self.music_vol.valueChanged.connect(self._music_volume_changed)
        vrow.addWidget(self.music_vol)
        self.music_vol_label = label("70%", "MutedSm")
        vrow.addWidget(self.music_vol_label)
        vrow.addStretch(1)
        mv.addLayout(vrow)
        return card

    def browse_music(self):
        path = QFileDialog.getExistingDirectory(
            self, "选择音乐文件夹", self.music_dir.text().strip() or str(Path.home()))
        if path:
            self.music_dir.setText(path)

    def _music_volume_changed(self, value):
        self.music_vol_label.setText(f"{value}%")
        cfg["music_volume"] = int(value)
        player = getattr(self.win, "music", None)
        if player is not None and getattr(player, "audio", None) is not None:
            try:
                player._volume()
            except Exception:
                pass

'''
s = s.replace(mark, music_method + mark, 1)

# 4) load_values 里回填
old_load = '        self.ms_cid.setText(str(cfg.get("ms_client_id") or ""))\n'
assert old_load in s
new_load = old_load + ('        self.music_chk.setChecked(bool(cfg.get("music_enabled")))\n'
                       '        self.music_dir.setText(str(cfg.get("music_dir") or ""))\n'
                       '        self.music_vol.setValue(int(cfg.get("music_volume", 70) or 0))\n'
                       '        self.music_vol_label.setText(f"{self.music_vol.value()}%")\n')
s = s.replace(old_load, new_load, 1)

# 5) save() 里落地并立即生效
old_save = '        cfg["theme"] = _theme.current_theme()\n'
assert old_save in s
new_save = old_save + ('        cfg["music_enabled"] = bool(self.music_chk.isChecked())\n'
                       '        cfg["music_dir"] = self.music_dir.text().strip()\n'
                       '        cfg["music_volume"] = int(self.music_vol.value())\n')
s = s.replace(old_save, new_save, 1)

old_tail = '        cfg.save()\n        self.tip.setText("已保存 ✔")\n'
assert old_tail in s
new_tail = ('        cfg.save()\n'
            '        if hasattr(self.win, "music_toggle"):\n'
            '            try:\n'
            '                self.win.music_toggle(cfg["music_enabled"], cfg["music_dir"])\n'
            '            except Exception:\n'
            '                pass\n'
            '        self.tip.setText("已保存 ✔")\n')
s = s.replace(old_tail, new_tail, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pages ok")
