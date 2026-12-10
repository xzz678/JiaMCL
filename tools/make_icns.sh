#!/bin/sh
# 用 assets/icon.png 生成 macOS 的 assets/icon.icns（只用系统自带 sips / iconutil）
# 用法：sh tools/make_icns.sh [源图]
set -e
cd "$(dirname "$0")/.."
SRC="${1:-assets/icon.png}"
[ -f "$SRC" ] || { echo "找不到 $SRC"; exit 1; }

TMP="$(mktemp -d)"
mkdir -p "$TMP/icon.iconset"
for s in 16 32 128 256 512; do
  sips -z "$s" "$s" "$SRC" --out "$TMP/icon.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z $((s*2)) $((s*2)) "$SRC" --out "$TMP/icon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$TMP/icon.iconset" -o assets/icon.icns
rm -rf "$TMP"
echo "已生成 assets/icon.icns"
