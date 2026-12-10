from core import ai

r = ai.translate("Sodium is a rendering engine replacement that greatly improves frame rates.")
print("T:", r.get("ok"), (r.get("text") or r.get("error"))[:150])

r2 = ai.chat([], "客户端装了什么模组会掉帧？简短说三条")
print("C:", r2.get("ok"), (r2.get("text") or r2.get("error"))[:150])
print("LAST_ERROR:", ai.LAST_ERROR)
