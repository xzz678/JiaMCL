import pathlib
p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\authlib.py")
s = p.read_text("utf-8")
old = '''    if "invalid credentials" in low or "invalid password" in low:
        return "账号或密码不对，注意 LittleSkin 是用「邮箱」或「角色名」登录"'''
new = '''    if ("invalid credentials" in low or "invalid password" in low
            or "incorrect" in low or "密码" in msg):
        return "账号或密码不对，注意 LittleSkin 是用「邮箱」或「角色名」登录"'''
assert s.count(old) == 1
s = s.replace(old, new)
old2 = '''    if status == 403:
        return "皮肤站拒绝了这次请求（403），请检查账号状态"'''
new2 = '''    if status == 403:
        return "皮肤站拒绝了这次请求（403）：账号或密码可能不对"'''
assert s.count(old2) == 1
s = s.replace(old2, new2)
p.write_text(s, "utf-8")
print("ok")