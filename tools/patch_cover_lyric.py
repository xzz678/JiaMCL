import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\qqmusic.py"
src = io.open(p, encoding="utf-8").read()

# 1) 搜索结果带专辑封面 mid
old = '''            album = item.get("albumname") or ""
            if isinstance(item.get("album"), dict):
                album = item["album"].get("name") or album
            out.append({
                "mid": mid,
                "name": name.strip(),
                "singer": singers,
                "album": album,'''
new = '''            album = item.get("albumname") or ""
            albummid = item.get("albummid") or ""
            if isinstance(item.get("album"), dict):
                album = item["album"].get("name") or album
                albummid = item["album"].get("mid") or albummid
            out.append({
                "mid": mid,
                "name": name.strip(),
                "singer": singers,
                "album": album,
                "albummid": albummid,'''
assert old in src
src = src.replace(old, new)

# 2) 歌词接口
old = '''    # ---------------- 播放直链'''
new = '''    # ---------------- 歌词
    def lyric(self, songmid: str) -> str:
        """取 LRC 文本（免登录）。失败返回空串。"""
        if not songmid:
            return ""
        q = urllib.parse.urlencode({"songmid": songmid, "format": "json",
                                    "nobase64": 1, "g_tk": 5381,
                                    "loginUin": 0, "hostUin": 0,
                                    "inCharset": "utf8", "outCharset": "utf-8",
                                    "notice": 0, "platform": "yqq.json",
                                    "needNewCode": 0})
        try:
            _, body = self._request(
                "https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg?" + q,
                headers={"Referer": "https://y.qq.com/portal/player.html"})
        except Exception:
            return ""
        try:
            data = json.loads(body.decode("utf-8", "ignore"))
            text = data.get("lyric") or ""
        except Exception:
            return ""
        return html_unescape(text)

    # ---------------- 播放直链'''
assert old in src
src = src.replace(old, new)

# 3) 依赖
src = src.replace("import json\nimport random",
                  "import html\nimport json\nimport random")
src = src.replace('''def hash33(text: str) -> int:''',
                  '''def html_unescape(text: str) -> str:
    """QQ 音乐接口返回的歌词是 HTML 实体（&#10; 换行等）。"""
    t = text or ""
    t = t.replace("&#10;", "\\n").replace("&nbsp;", " ").replace("&amp;", "&")
    return html.unescape(t)


def hash33(text: str) -> int:''')
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("qqmusic ok")
