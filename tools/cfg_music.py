import io
p = r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\config.py"
s = io.open(p, encoding="utf-8").read()
old = '    "theme": "sakura",\n    "account": {},\n}'
new = ('    "theme": "sakura",\n    "account": {},\n'
       '    "music_enabled": False,\n    "music_dir": "",\n    "music_volume": 70,\n}')
assert old in s
io.open(p, "w", encoding="utf-8", newline="\n").write(s.replace(old, new))
print("config ok")
