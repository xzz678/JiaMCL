"""实测网易云 weapi：申请二维码 / 搜索 / 取直链。"""
from core import netease

try:
    key, text = netease.qr_new()
    print("QR ok, key 长度:", len(key), "内容:", text[:60])
    print("轮询:", netease.qr_check(key))
except Exception as e:
    print("QR 失败:", type(e).__name__, e)

try:
    songs = netease.search("周杰伦")
    print("搜索条数:", len(songs))
    for s in songs[:3]:
        print("  ", s["name"], "-", s["artists"])
    if songs:
        u = netease.song_url(songs[0]["id"])
        print("直链:", (u or "（空，可能需要登录/VIP）")[:80])
except Exception as e:
    print("搜索失败:", type(e).__name__, e)
