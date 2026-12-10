"""用「落樱池」截图生成启动器图标：圆角方形裁剪 + 多尺寸 ICO。"""
import os
import struct
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QGuiApplication, QImage, QPainter,  # noqa: E402
                           QPainterPath)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r"E:\HugoMoveData\User\zhang\Pictures\落樱池重置.png"
OUT = os.path.join(ROOT, "assets")
SIZES = [256, 128, 64, 48, 32, 24, 16]


def rounded(src: QImage, size: int, radius_ratio=0.22) -> QImage:
    scaled = src.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    x = max(0, (scaled.width() - size) // 2)
    y = max(0, (scaled.height() - size) // 2)
    scaled = scaled.copy(x, y, size, size).convertToFormat(QImage.Format_ARGB32)

    out = QImage(size, size, QImage.Format_ARGB32)
    out.fill(Qt.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    r = size * radius_ratio
    path.addRoundedRect(QRectF(0, 0, size, size), r, r)
    p.setClipPath(path)
    p.drawImage(0, 0, scaled)
    p.end()
    return out


def png_bytes(img: QImage) -> bytes:
    from PySide6.QtCore import QBuffer, QByteArray
    buf = QBuffer()
    buf.open(QBuffer.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def write_ico(images, path):
    datas = [(im.width(), png_bytes(im)) for im in images]
    n = len(datas)
    header = struct.pack("<HHH", 0, 1, n)
    offset = 6 + 16 * n
    entries, blobs = b"", b""
    for size, data in datas:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        blobs += data
        offset += len(data)
    with open(path, "wb") as f:
        f.write(header + entries + blobs)


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841
    os.makedirs(OUT, exist_ok=True)
    src = QImage(SRC)
    if src.isNull():
        raise SystemExit("读不到源图: " + SRC)

    # 以手写体「JiaMC」的字形中心（约 477, 415）为九宫格中心裁剪，
    # 保证文字在图标里是正的居中，而不是偏右下。
    side = min(src.height(), 660)
    cx, cy = 477, 415
    x0 = max(0, min(src.width() - side, cx - side // 2))
    y0 = max(0, min(src.height() - side, cy - side // 2))
    box = QRect(x0, y0, side, side)
    crop = src.copy(box)

    logo = rounded(crop, 512)
    icon = rounded(crop, 256)
    logo.save(os.path.join(OUT, "logo.png"), "PNG")
    icon.save(os.path.join(OUT, "icon.png"), "PNG")
    write_ico([rounded(crop, s) for s in SIZES], os.path.join(OUT, "icon.ico"))
    print("crop", box, "logo", os.path.getsize(os.path.join(OUT, "logo.png")),
          "ico", os.path.getsize(os.path.join(OUT, "icon.ico")))


if __name__ == "__main__":
    main()