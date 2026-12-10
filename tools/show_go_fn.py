import io

p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\login_go.txt"
raw = io.open(p, encoding="utf-8").read()
for fn in ("qqWXLoginDataCookies", "normalizeQQMusicCookies"):
    i = raw.find("func " + fn)
    print("=" * 70)
    print(raw[i:i + 1500])
