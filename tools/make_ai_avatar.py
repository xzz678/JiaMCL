"""把上传的角色图抠背景 → 正方形透明 PNG 图标。"""
from collections import Counter
from pathlib import Path

from PIL import Image

SRC = Path(r"C:\Users\zhang\OneDrive\Documents\Tencent Files\353472505\nt_qq\nt_data\Pic\2026-12\Ori\97981eb5c9795e0eca7a14c580180fd2.webp")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

im = Image.open(SRC).convert("RGBA")
w, h = im.size
px = im.load()

# 1) 找背景色：四角取样出现最多的颜色
corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
bg = Counter([c[:3] for c in corners]).most_common(1)[0][0]
print("背景色:", bg, "尺寸:", im.size)

# 2) 按容差抠成透明（像素图背景纯色，容差 18 足够干净）
tol = 18
for y in range(h):
    for x in range(w):
        r, g, b, a = px[x, y]
        if abs(r - bg[0]) <= tol and abs(g - bg[1]) <= tol and abs(b - bg[2]) <= tol:
            px[x, y] = (0, 0, 0, 0)

# 3) 用 alpha 求包围盒，裁掉空白
bbox = im.getbbox()
im = im.crop(bbox)
cw, ch = im.size
side = max(cw, ch)

# 4) 补成正方形（透明居中）
sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
sq.paste(im, ((side - cw) // 2, (side - ch) // 2), im)

# 5) 输出多尺寸：按钮用 96，高清 256
sq.resize((256, 256), Image.NEAREST).save(OUT_DIR / "ai_avatar.png")
sq.resize((96, 96), Image.NEAREST).save(OUT_DIR / "ai_avatar_96.png")
print("已输出:", OUT_DIR / "ai_avatar.png", sq.size, "裁切:", bbox)
