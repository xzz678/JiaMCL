import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\qqmusic.py"
src = io.open(p, encoding="utf-8").read()

old = '''        url = "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?" + q
        body = b""
        for attempt in range(4):
            try:
                _, body = self._request(url, headers={"Referer": "https://y.qq.com/n/ryqq/search"})
                break
            except Exception:
                if attempt == 3:
                    return []
                time.sleep(0.35 + 0.25 * attempt)
'''

new = '''        body = b""
        for base in ("https://c.y.qq.com/soso/fcgi-bin/search_for_qq_cp?",
                     "https://c.y.qq.com/soso/fcgi-bin/client_search_cp?"):
            for attempt in range(3):
                try:
                    _, body = self._request(base + q, headers={"Referer": "https://y.qq.com/"})
                    break
                except Exception:
                    body = b""
                    time.sleep(0.3 + 0.2 * attempt)
            if body:
                break
        if not body:
            return []
'''

assert old in src, "block not found"
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("patched endpoint ok")
