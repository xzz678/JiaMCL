"""验证 AES 实现（NIST 已知向量）+ weapi 原始响应诊断。"""
import urllib.parse
import urllib.request

from core import netease

# AES-128 ECB 已知向量
key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
pt = bytes.fromhex("00112233445566778899aabbccddeeff")
ct = netease._encrypt_block(pt, netease._expand_key(key))
print("AES 向量:", ct.hex(), "期望 69c4e0d86a7b0430d8cdb78070b4c55a",
      "OK" if ct.hex() == "69c4e0d86a7b0430d8cdb78070b4c55a" else "错")

params = netease._weapi_params({"type": 1})
print("params 长度:", len(params["params"]), "encSecKey 长度:", len(params["encSecKey"]))

body = urllib.parse.urlencode(params).encode()
req = urllib.request.Request("https://music.163.com/weapi/login/qrcode/unikey?csrf_token=",
                             data=body, headers={
                                 "User-Agent": netease.UA,
                                 "Referer": "https://music.163.com/",
                                 "Content-Type": "application/x-www-form-urlencoded"})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print("HTTP", r.status, "长度", len(r.read()))
except Exception as e:
    print("HTTP 异常:", e)
