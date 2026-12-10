"""探测 pollinations 的可用调用方式（短 prompt 是否稳定、referrer 是否解锁长 prompt）。"""
import json
import time
import urllib.parse
import urllib.request

BASE = "https://text.pollinations.ai/"
UA = "Mozilla/5.0 JiaMCL"


def get(prompt, extra="", timeout=25):
    url = BASE + urllib.parse.quote(prompt, safe="") + extra
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/plain"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")[:120]
    except Exception as e:
        return "ERR", str(e)[:120]


def post(body, timeout=25):
    req = urllib.request.Request(
        BASE + "openai",
        data=json.dumps(body).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/json",
                 "Referer": "https://jiamc.cc/", "Origin": "https://jiamc.cc"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8", "ignore"))
            ch = (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
            return r.status, ch[:120]
    except Exception as e:
        return "ERR", str(e)[:120]


long_p = "Minecraft " * 80 + "一句话总结"

print("A get 短+referrer:", get("一句话介绍Fabric", "?referrer=jiamc.cc&model=openai"))
print("B get 长+referrer:", get(long_p, "?referrer=jiamc.cc&model=openai")[0:2])
print("C get 短 无参:", get("一句话介绍Forge")[0:2])
time.sleep(1)
print("D post openai+referrer:", post({"model": "openai", "referrer": "jiamc.cc",
      "messages": [{"role": "user", "content": "一句话介绍NeoForge"}]}))
time.sleep(1)
print("E post 带私key:", post({"model": "openai", "messages": [
      {"role": "user", "content": "用一句话说明 Fabric 和 Forge 的区别"}]}))
