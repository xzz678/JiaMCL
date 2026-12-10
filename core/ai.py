"""内置 AI 助手（玩家无需填写任何 Key）。

通道 1（首选）：本服务器代理  POST {server_base}/ai.php
    —— 服务器上配好一次 Key，所有玩家都能用，聊天/翻译/排错都走它。
通道 2（兜底）：免 Key 公共接口 POST https://text.pollinations.ai/openai
    —— 有速率配额，可能 402/503，只在小流量时可用。
两条都失败就返回中文提示，不崩、不卡 UI。
"""
import json
import random
import time
import urllib.parse
import urllib.request

BASE = "https://text.pollinations.ai/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) JiaMCL-AI/1.6.6"

PERSONA = (
    "你是 JiaMCL（我的世界启动器）内置的中文助手。回答简短口语化，200 字以内，"
    "涉及版本/加载器(Forge/Fabric/NeoForge)/Java/内存/模组冲突/闪退日志时给出可执行步骤。"
)

LAST_ERROR = ""


def _proxy_url():
    try:
        from core import config
        base = (config.Config.load().get("server_base") or "").rstrip("/")
    except Exception:  # noqa: BLE001
        base = ""
    if not base:
        try:
            from core.config import DEFAULT_SERVER_BASE
            base = DEFAULT_SERVER_BASE.rstrip("/")
        except Exception:  # noqa: BLE001
            return ""
    return base + "/ai.php"


def _http_json(url, payload=None, headers=None, timeout=30):
    data = None
    hdrs = {"User-Agent": UA, "Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=hdrs,
                                 method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def _via_proxy(messages, timeout=30):
    url = _proxy_url()
    if not url:
        raise RuntimeError("未配置服务器地址")
    d = _http_json(url, {"messages": messages}, timeout=timeout)
    if not d.get("ok"):
        raise RuntimeError(str(d.get("error") or "服务器 AI 未就绪")[:120])
    txt = (d.get("text") or "").strip()
    if not txt:
        raise RuntimeError("服务器 AI 返回为空")
    return txt


def _via_public(messages, timeout=30, retries=2):
    payload = {"model": "openai", "messages": messages, "private": True,
               "referrer": "jiamc.cc"}
    err = ""
    for attempt in range(retries + 1):
        try:
            d = _http_json(BASE + "openai", payload, timeout=timeout,
                           headers={"Referer": "https://jiamc.cc/",
                                    "Origin": "https://jiamc.cc"})
            txt = (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
            txt = (txt or "").strip()
            if txt:
                return txt
            err = "空回复"
        except Exception as e:  # noqa: BLE001
            err = "%s: %s" % (type(e).__name__, e)
        if attempt < retries:
            time.sleep(1.5 * (attempt + 1) + random.random())
    raise RuntimeError(err or "AI 无响应")


def _get_short(prompt, timeout=20):
    one = " ".join(str(prompt).split())[:180]
    url = BASE + urllib.parse.quote(one, safe="") + "?model=openai&private=true"
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "text/plain",
                                               "Referer": "https://jiamc.cc/"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore").strip()


def _run(messages, fallback_prompt, timeout=30):
    global LAST_ERROR
    errors = []
    for fn in (_via_proxy, _via_public):
        try:
            return {"ok": True, "text": fn(messages, timeout=timeout)}
        except Exception as e:  # noqa: BLE001
            errors.append(str(e)[:80])
    try:
        txt = _get_short(fallback_prompt)
        if txt:
            return {"ok": True, "text": txt}
    except Exception as e:  # noqa: BLE001
        errors.append(str(e)[:80])
    LAST_ERROR = " | ".join(errors)[:200]
    return {"ok": False, "error": "AI 暂时用不了（服务器 AI 未配置或公共接口繁忙），稍后再试。"}


def chat(history, question, timeout=30):
    msgs = [{"role": "system", "content": PERSONA}]
    for role, text in list(history)[-8:]:
        msgs.append({"role": "assistant" if role == "助手" else "user",
                     "content": str(text)[:400]})
    msgs.append({"role": "user", "content": str(question)[:800]})
    r = _run(msgs, question, timeout=timeout)
    if not r.get("ok"):
        return {"ok": True, "text": _mark_local(_local_answer(question))}
    return r


def translate(text, timeout=30):
    src = str(text or "").strip()[:600]
    msgs = [{"role": "system", "content": "你是翻译。只输出简体中文译文，不要解释、不要保留原文、不要加引号。"},
            {"role": "user", "content": src}]
    return _run(msgs, "翻译成中文，只输出译文：" + src[:120], timeout=timeout)


def _key_error_line(log_text):
    """从日志里挑出最有信息量的那一行（异常/错误/版本号等）。"""
    text = str(log_text or "")
    keys = ("Exception", "Error", "error", "Caused by", "UnsupportedClassVersion",
            "OutOfMemory", "Could not", "Failed", "Mod resolution", "incompatible")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    hit = ""
    for ln in reversed(lines):
        if any(k in ln for k in keys):
            hit = ln
            break
    if not hit and lines:
        hit = lines[-1]
    return hit[:160]


def help_launch(log_text, timeout=35):
    log = str(log_text or "")[-900:] or "（没有抓到日志）"
    key = _key_error_line(log)
    msgs = [{"role": "system", "content":
             "你是 Minecraft 启动排错专家。中文回答，先列最可能的 2~3 个原因，每个原因跟一句具体操作，200 字以内。"},
            {"role": "user", "content": "启动失败了，关键报错：" + key}]
    r = _run(msgs, "Minecraft启动失败：" + key, timeout=timeout)
    if not r.get("ok"):
        hint = _local_answer(key or "崩溃 冲突")
        return {"ok": True, "text": _mark_local(hint)}
    return r


def ask(prompt, timeout=30):
    return _run([{"role": "system", "content": PERSONA},
                 {"role": "user", "content": str(prompt)[:800]}], prompt, timeout=timeout)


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
    return text + "\n\n（当前没连上在线 AI，这是启动器内置的答案）"
