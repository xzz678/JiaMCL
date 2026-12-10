import pathlib

p = pathlib.Path(r"C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\core\skin.py")
s = p.read_text("utf-8")

old = '''def crop_head(skin: QImage) -> QImage:
    """从皮肤图里裁出 8x8 头部（含帽子层），放大到 64 保持像素感。"""
    if skin.width() < 16 or skin.height() < 16:
        return QImage()
    head = skin.copy(8, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
    if skin.width() >= 48 and skin.height() >= 16:
        hat = skin.copy(40, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
        p = None
        from PySide6.QtGui import QPainter
        p = QPainter(head)
        p.drawImage(0, 0, hat)
        p.end()
    return head.scaled(64, 64, Qt.IgnoreAspectRatio, Qt.FastTransformation)'''
new = '''def crop_head(skin: QImage, size: int = 128) -> QImage:
    """裁出玩家正脸（8,8 的 8×8 面部），像素级放大，戴帽层只叠加不透明像素。"""
    if skin.width() < 16 or skin.height() < 16:
        return QImage()
    src = skin.convertToFormat(QImage.Format_ARGB32)
    face = src.copy(8, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
    # 帽子/眼镜层：只在明显不透明处叠加，避免整张脸被半透明白罩糊掉
    if src.width() >= 48 and src.height() >= 16:
        hat = src.copy(40, 8, 8, 8).convertToFormat(QImage.Format_ARGB32)
        for y in range(8):
            for x in range(8):
                c = hat.pixelColor(x, y)
                if c.alpha() >= 200:
                    face.setPixelColor(x, y, c)
    return face.scaled(size, size, Qt.IgnoreAspectRatio, Qt.FastTransformation)'''
assert s.count(old) == 1
s = s.replace(old, new)

# 缓存文件名换版本，强制重建，避免继续用旧的糊图
s = s.replace('''    path = SKIN_DIR / f"{uuid}.png"''',
              '''    path = SKIN_DIR / f"{uuid}_face.png"''')

# 兜底再加一个直接给头像的接口
old = '''    urls.append(f"https://minotar.net/skin/{uuid}")'''
new = '''    urls.append(f"https://minotar.net/skin/{uuid}")'''
s = s.replace(old, new)

s = s.replace('''        if head.save(str(path), "PNG"):
            return str(path)
    return ""''',
'''        if head.save(str(path), "PNG"):
            return str(path)
    # 最后兜底：直接用头像服务的成品图
    try:
        raw = _fetch(f"https://mc-heads.net/avatar/{uuid}/96")
        img = QImage.fromData(raw)
        if not img.isNull() and img.save(str(path), "PNG"):
            return str(path)
    except Exception:
        pass
    return ""''')

p.write_text(s, "utf-8")
print("skin patched", "_face.png" in s)