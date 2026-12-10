import sys
sys.path.insert(0, r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL")
from core import netease

print("cookies:", bool(netease.load_auth()))
print("account:", netease.user_info())
