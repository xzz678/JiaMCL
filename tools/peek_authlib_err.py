import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from core import authlib

status, raw = authlib._request(authlib.DEFAULT_API_ROOT + "/authserver/authenticate", {
    "username": "not_a_real_user_zzz", "password": "wrongpassword",
    "clientToken": "abc", "agent": {"name": "Minecraft", "version": 1}})
print(status, raw[:300].decode("utf-8", "replace"))