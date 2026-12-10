import time
from core import ai

def t(name, msgs):
    try:
        print(name, "->", ai._post(msgs, retries=0)[:90])
    except Exception as e:  # noqa
        print(name, "-> ERR", str(e)[:80])
    time.sleep(2)

t("A 单user短", [{"role": "user", "content": "一句话说Fabric优点"}])
t("B 加system", [{"role": "system", "content": "你是MC助手，用中文简短回答。"},
                 {"role": "user", "content": "一句话说Forge优点"}])
t("C 单user长", [{"role": "user", "content": "Minecraft 掉帧怎么办？" + "请给三条建议。" * 20}])
t("D 单user中文长", [{"role": "user", "content": "我在玩1.20.1 Fabric，装了Sodium和Iris，"
                       "开了光影后只有30帧，内存分了4G，显卡是GTX1650。请给三条提升帧率的建议。"}])
