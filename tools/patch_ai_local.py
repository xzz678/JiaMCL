"""断网/接口繁忙时用本地知识兜底，避免 AI 页弹「报错」。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "core" / "ai.py"
t = p.read_text("utf-8")

LOCAL = '''

# ---------------- 本地兜底知识（没网也能答常见问题） ----------------
LOCAL_KB = [
    (("java", "jdk", "jre", "版本用", "用哪个java"),
     "Java 版本对：1.20.5 及以上用 Java 21；1.18～1.20.4 用 Java 17；1.17 用 Java 16；"
     "1.16.5 及以下用 Java 8。装多个版本后，在「设置」里把 Java 路径指到对应那个。"),
    (("内存", "ram", "分配多少", "卡顿"),
     "8G 内存的电脑给游戏 2～3G；16G 给 4～6G，别超过物理内存的一半，系统还要留 2G。"
     "内存不是越大越流畅，开太大反而启动更慢。"),
    (("冲突", "崩溃", "闪退", "missing", "incompatible"),
     "先只留 Fabric API（或 Forge 本体）启动一次：能进说明是模组冲突。"
     "然后把模组一半一半往里加（二分法），哪批加了就崩，问题就在那批里。"
     "日志里搜 “Missing or unsupported”，后面跟着的模组名就是元凶。"),
    (("掉帧", "帧数", "光影", "fps"),
     "先装 Sodium（Fabric）/ Embeddium（Forge）提升基础帧率；开光影用 Iris + 光影包，"
     "阴影分辨率降到 1024、视距 8 以内。驱动别用老版本。"),
    (("登录", "账号", "注册", "密码"),
     "点标题栏右侧的「登录」注册/登录，账号存在服务器上，换电脑也能用。"
     "提示连不上就是地址或端口问题：默认内置 http://m.jiamc.cc:35164/jiamc。"),
    (("下载", "很慢", "速度", "源"),
     "下载慢就换下载源（BMCLAPI），或在「设置」里把并发调低；大整合包建议先单独下原版再装模组。"),
]


def _local_answer(question):
    q = str(question or "").lower()
    for keys, ans in LOCAL_KB:
        if any(k in q for k in keys):
            return ans
    return ("这个我暂时没连上在线模型。常见问题我可以直接答：Java 版本怎么选、内存给多少、"
            "模组冲突怎么排查、光影掉帧、账号登录、下载慢——直接问关键词就行。")


def _mark_local(text):
    return text + "\\n\\n（当前没连上在线 AI，这是启动器内置的答案）"
'''

if "LOCAL_KB" not in t:
    t = t + LOCAL

# chat / help_launch 失败时走本地兜底，不再弹「报错」
t = t.replace('''    msgs.append({"role": "user", "content": str(question)[:800]})
    return _run(msgs, question, timeout=timeout)''',
'''    msgs.append({"role": "user", "content": str(question)[:800]})
    r = _run(msgs, question, timeout=timeout)
    if not r.get("ok"):
        return {"ok": True, "text": _mark_local(_local_answer(question))}
    return r''')

t = t.replace('''    return _run(msgs, "Minecraft启动失败：" + key, timeout=timeout)''',
'''    r = _run(msgs, "Minecraft启动失败：" + key, timeout=timeout)
    if not r.get("ok"):
        hint = _local_answer(key or "崩溃 冲突")
        return {"ok": True, "text": _mark_local(hint)}
    return r''')

p.write_text(t, "utf-8")
print("LOCAL_KB:", "LOCAL_KB" in t, "| chat 兜底:", "_mark_local(_local_answer(question))" in t)
