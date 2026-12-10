from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------- 1) 搜索封面：兼容 album.picUrl / al.picUrl
p = ROOT / "core" / "netease.py"
t = p.read_text("utf-8")
old = '''        for s in song_detail(ids):
            covers[s.get("id")] = ((s.get("al") or {}).get("picUrl")) or ""'''
new = '''        for s in song_detail(ids):
            al = s.get("al") or s.get("album") or {}
            covers[s.get("id")] = al.get("picUrl") or ""'''
assert old in t
p.write_text(t.replace(old, new), "utf-8")

# ---------------- 2) 主窗口：AI 可调用的动作层
p = ROOT / "ui" / "main_window.py"
t = p.read_text("utf-8")

anchor = '''    def goto_page(self, index):'''
actions = '''    # ================= AI 操作层：让 AI 能直接驱动启动器 =================
    AI_PAGES = {"首页": 0, "启动": 0, "实例": 1, "版本": 2, "下载": 2,
                "资源": 3, "模组": 3, "音乐": 4, "联机": 5, "皮肤": 6,
                "java": 7, "Java": 7, "设置": 8}

    def ai_help(self) -> str:
        return ("我能直接操作启动器：\\n"
                "· 打开/切到某页（首页、实例、版本、资源、音乐、联机、皮肤、Java、设置）\\n"
                "· 启动游戏 / 关掉游戏\\n"
                "· 搜模组 xxx、下一首、暂停 / 继续播放\\n"
                "· 换主题（樱粉/雾蓝/薄荷/暖沙）、开/关灵动视效\\n"
                "· 检查更新、打开官网、打开音乐目录\\n"
                "· 切 QQ 音乐 / 网易云音乐、同步我喜欢")

    def ai_action(self, text: str):
        """返回 (是否已处理, 回复文本)。"""
        q = (text or "").strip()
        low = q.lower()
        if not q:
            return False, ""
        if any(k in q for k in ("你能做什么", "会什么", "能干什么", "帮助", "help")):
            return True, self.ai_help()

        # 页面跳转
        for name, idx in self.AI_PAGES.items():
            if ("打开" in q or "进入" in q or "切到" in q or "去" in q
                    or "回到" in q) and name.lower() in low:
                self.goto_page(idx)
                return True, "已切到「%s」页。" % name

        if any(k in q for k in ("启动游戏", "开游戏", "开始游戏", "进游戏")):
            self.goto_page(0)
            self.home.on_launch()
            return True, "已开始启动游戏，进度看首页的进度条。"

        if any(k in q for k in ("关闭游戏", "关掉游戏", "结束游戏", "杀进程")):
            self.home.kill_game()
            return True, "已尝试结束游戏进程。"

        if "下一首" in q or "next" in low:
            self.music_page.next_track()
            return True, "已切到下一首。"

        if "暂停" in q or "暂" == q:
            self.music_page.toggle_play()
            return True, "已切换播放/暂停。"

        if "继续播放" in q or "播放" in q and "音乐" in q:
            self.goto_page(4)
            return True, "已切到音乐页。"

        if "qq音乐" in low or "QQ音乐" in q:
            self.goto_page(4)
            self.music_hub.show_tab(0)
            return True, "已切到 QQ 音乐。"
        if "网易云" in q:
            self.goto_page(4)
            self.music_hub.show_tab(1)
            return True, "已切到网易云音乐。"

        if "我喜欢" in q or "同步" in q and "红心" in q:
            self.goto_page(4)
            self.music_hub.show_tab(1)
            self.netease_page.load_like()
            return True, "正在同步「我喜欢」歌单。"

        for key, name in (("樱粉", "sakura"), ("雾蓝", "mist"),
                          ("薄荷", "mint"), ("暖沙", "dune")):
            if key in q or name in low:
                self.settings.apply_theme(name)
                return True, "配色已换成%s。" % key

        if "灵动视效" in q or "玻璃" in q:
            on = not ("关" in q or "off" in low)
            _theme.set_glass(on)
            cfg["glass"] = bool(on)
            cfg.save()
            if hasattr(self.settings, "_sync_glass_btn"):
                self.settings._sync_glass_btn()
            return True, "灵动视效已%s。" % ("开启" if on else "关闭")

        if "检查更新" in q or "更新" in q and "检查" in q:
            self.settings.check_update_now()
            return True, "已开始检查新版本。"

        if "官网" in q:
            self.settings.open_website()
            return True, "已打开官网。"

        if "音乐目录" in q:
            self.settings.open_music_dir()
            return True, "已打开本地音乐目录。"

        # 搜模组 / 版本
        for pre in ("搜模组", "搜索模组", "找模组", "搜资源"):
            if pre in q:
                kw = q.split(pre, 1)[1].strip(" ：:，,")
                if kw:
                    self.goto_page(3)
                    self.content.search.setText(kw)
                    self.content.do_search()
                    return True, "已在资源页搜索「%s」。" % kw
                self.goto_page(3)
                return True, "已打开资源页，直接输入关键词搜吧。"

        if "安装" in q and ("版本" in q or "forge" in low or "fabric" in low):
            self.goto_page(2)
            return True, "已打开版本页，选好版本点「安装」。" 

        return False, ""

    def goto_page(self, index):'''
assert anchor in t
t = t.replace(anchor, actions, 1)
p.write_text(t, "utf-8")

# ---------------- 3) AI 对话框：先走本地动作，再走在线 AI
p = ROOT / "ui" / "ai_dialog.py"
t = p.read_text("utf-8")
old = '''        self.input.clear()
        self.bubble(q, mine=True)
        self.history.append(("用户", q))
        self.busy(True)'''
new = '''        self.input.clear()
        self.bubble(q, mine=True)
        self.history.append(("用户", q))

        # 先看是不是「操作启动器」的指令，命中就直接执行，不走网络
        try:
            win = self.parent()
            if win is not None and hasattr(win, "ai_action"):
                handled, reply = win.ai_action(q)
                if handled:
                    self.history.append(("助手", reply))
                    self.bubble(reply, mine=False)
                    self.busy(False)
                    return
        except Exception:
            pass

        self.busy(True)'''
assert old in t
t = t.replace(old, new, 1)
p.write_text(t, "utf-8")
print("patched: covers + ai actions")
