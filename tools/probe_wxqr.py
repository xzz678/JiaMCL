import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.qqmusic import UA  # noqa: E402

QR = ("https://open.weixin.qq.com/connect/qrconnect?appid=wx48db31d50e334801"
      "&scope=snsapi_login&redirect_uri=https%3A%2F%2Fy.qq.com%2Fwkframe%2Fclient%2Flogin_success.html")

jar = {}


def get(url, ref="https://y.qq.com/"):
    hdr = {"User-Agent": UA, "Referer": ref}
    if jar:
        hdr["Cookie"] = "; ".join(f"{k}={v}" for k, v in jar.items())
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=15) as resp:
        for line in resp.headers.get_all("Set-Cookie") or []:
            p = line.split(";", 1)[0]
            if "=" in p:
                k, v = p.split("=", 1)
                jar[k.strip()] = v.strip()
        return resp.getcode(), resp.read()


code, body = get(QR)
text = body.decode("utf-8", "ignore")
print("qr page", code, len(text))
for pat in (r"uuid\s*[:=]\s*[\"']([\w\-]{10,})[\"']", r"uuid=([\w\-]{10,})"):
    m = re.search(pat, text)
    if m:
        print("uuid", m.group(1))
        uuid = m.group(1)
        break
else:
    print(text[:1500])

img_url = f"https://open.weixin.qq.com/connect/qrcode/{uuid}"
code2, png = get(img_url)
print("qr img", code2, len(png), png[:8])
open(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\wx_qr.png", "wb").write(png)

c3, poll = get(f"https://lp.open.weixin.qq.com/connect/l/qrconnect?uuid={uuid}&_={int(time.time()*1000)}",
               ref="https://open.weixin.qq.com/")
print("poll", c3, poll.decode("utf-8", "ignore")[:200])
