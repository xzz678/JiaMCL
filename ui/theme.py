"""浅色简约主题：多套配色 + 全局样式表 + 自绘控件。

设计原则：白底卡片 + 1px 浅灰描边 + 单一强调色，不用大面积渐变与重阴影。
配色通过 set_theme() 切换，样式表按当前配色重新生成。
"""
import math
import os
import re
from functools import lru_cache

from PySide6.QtCore import (QEasingCurve, QParallelAnimationGroup, QPointF,
                            QPropertyAnimation, QRectF,
                            QSequentialAnimationGroup, Qt, QVariantAnimation)
from PySide6.QtGui import (QColor, QFont, QIcon, QImage, QLinearGradient,
                           QRadialGradient, QPainter, QPainterPath, QPen, QPixmap,
                           QVector3D)
from PySide6.QtWidgets import (QAbstractButton, QApplication, QFrame,
                               QGraphicsDropShadowEffect, QGraphicsOpacityEffect,
                               QGraphicsScale, QLabel, QPushButton,
                               QSizePolicy, QWidget)

from core.config import DATA_DIR
from core.plat import font_stack_css, mono_stack_css, ui_font_name

FONT = font_stack_css()
MONO_FONT = mono_stack_css()

# 每套主题的键：强调色三档 + 淡底 + 文字/描边/背景
PALETTES = {
    "sakura": {
        "label": "樱粉",
        "primary": "#E9558A", "primary_dark": "#C33F6F", "primary_light": "#F5A7C2",
        "primary_soft": "#FDF0F5", "ink": "#1F2937", "muted": "#8B95A3",
        "border": "#E9EDF3", "page_bg": "#F6F7F9", "card": "#FFFFFF",
        "swatch": "#E9558A",
    },
    "mist": {
        "label": "雾蓝",
        "primary": "#4F7CF7", "primary_dark": "#3A5FCB", "primary_light": "#A9BFF6",
        "primary_soft": "#EEF3FE", "ink": "#1B2433", "muted": "#8792A3",
        "border": "#E6EBF3", "page_bg": "#F5F7FB", "card": "#FFFFFF",
        "swatch": "#4F7CF7",
    },
    "mint": {
        "label": "薄荷",
        "primary": "#1FA97C", "primary_dark": "#17845F", "primary_light": "#A5DFC8",
        "primary_soft": "#ECF8F3", "ink": "#17292A", "muted": "#7F9490",
        "border": "#E5EFEA", "page_bg": "#F5FAF7", "card": "#FFFFFF",
        "swatch": "#1FA97C",
    },
    "dune": {
        "label": "暖沙",
        "primary": "#C97B4A", "primary_dark": "#A45F34", "primary_light": "#EAC2A5",
        "primary_soft": "#FBF1EA", "ink": "#2A2320", "muted": "#8E837C",
        "border": "#EFE9E3", "page_bg": "#F8F5F2", "card": "#FFFFFF",
        "swatch": "#C97B4A",
    },
    "grass": {
        "label": "草绿",
        "primary": "#3FAE4B", "primary_dark": "#2E8537", "primary_light": "#A9DCAE",
        "primary_soft": "#EEF8EF", "ink": "#1C2A1E", "muted": "#849486",
        "border": "#E4EFE5", "page_bg": "#F5FAF5", "card": "#FFFFFF",
        "swatch": "#3FAE4B",
    },
    "sky": {
        "label": "天空",
        "primary": "#3AA6D8", "primary_dark": "#2A80A8", "primary_light": "#A6D8EC",
        "primary_soft": "#EDF6FB", "ink": "#182A33", "muted": "#83949D",
        "border": "#E2EEF4", "page_bg": "#F4F9FC", "card": "#FFFFFF",
        "swatch": "#3AA6D8",
    },
    "gold": {
        "label": "金黄",
        "primary": "#D79A24", "primary_dark": "#AD7913", "primary_light": "#EFD29A",
        "primary_soft": "#FDF6E7", "ink": "#2B2417", "muted": "#948B78",
        "border": "#F0E8D6", "page_bg": "#FAF7F0", "card": "#FFFFFF",
        "swatch": "#D79A24",
    },
    "dusk": {
        "label": "暮紫",
        "primary": "#7A63D0", "primary_dark": "#5D49A8", "primary_light": "#C5BAEC",
        "primary_soft": "#F2EFFC", "ink": "#231F33", "muted": "#8C87A0",
        "border": "#E9E5F4", "page_bg": "#F7F5FC", "card": "#FFFFFF",
        "swatch": "#7A63D0",
    },
    "night": {
        "label": "夜墨",
        "primary": "#5A6478", "primary_dark": "#434B5C", "primary_light": "#AFB6C4",
        "primary_soft": "#F0F2F6", "ink": "#1A1F27", "muted": "#8890A0",
        "border": "#E3E7EE", "page_bg": "#F4F6F9", "card": "#FFFFFF",
        "swatch": "#5A6478",
    },
}
def _darken_palette(p: dict) -> dict:
    """把一套强调色转换为深色界面配色（所有页面统一深色）。"""
    out = dict(p)
    base = QColor(p["primary"])
    bg = QColor("#0d0f13")
    r = (base.red() * 0.20 + bg.red() * 0.80)
    g = (base.green() * 0.20 + bg.green() * 0.80)
    b = (base.blue() * 0.20 + bg.blue() * 0.80)
    out["primary_dark"] = base.lighter(138).name()
    out["primary_light"] = base.lighter(162).name()
    out["primary_soft"] = QColor(int(r), int(g), int(b)).name()
    out["ink"] = "#E8ECF3"
    out["muted"] = "#98A4B5"
    out["border"] = "#303642"
    out["page_bg"] = "#0B0D11"
    out["card"] = "#1A1D24"
    # swatch / label 保留原值，供设置页选择主题
    return out


for _key in list(PALETTES):
    PALETTES[_key] = _darken_palette(PALETTES[_key])

GLASS = False                     # 灵动视效（液态玻璃）开关
DEFAULT_THEME = "sakura"
_CURRENT = dict(PALETTES[DEFAULT_THEME])
_CURRENT_NAME = DEFAULT_THEME

PRIMARY = _CURRENT["primary"]
PRIMARY_DARK = _CURRENT["primary_dark"]
PRIMARY_LIGHT = _CURRENT["primary_light"]
PRIMARY_SOFT = _CURRENT["primary_soft"]
BORDER = _CURRENT["border"]
INK = _CURRENT["ink"]
MUTED = _CURRENT["muted"]
CARD = _CURRENT["card"]
PAGE_BG = _CURRENT["page_bg"]
DANGER = "#E5484D"

# 深色外壳色（#AARRGGBB）：所有页面统一深色，窗口背景纯黑、无光斑。
GLASS_RAIL_FILL = QColor(12, 14, 18, 232)
GLASS_RAIL_BORDER = QColor(255, 255, 255, 22)
GLASS_PANEL_FILL = QColor(18, 21, 26, 228)
GLASS_PANEL_BORDER = QColor(255, 255, 255, 24)
GLASS_PAGE_FILL = QColor(15, 17, 22, 208)
GLASS_PAGE_BORDER = QColor(255, 255, 255, 24)
GLASS_INDICATOR_FILL = QColor(255, 255, 255, 22)
GLASS_INDICATOR_BORDER = QColor(255, 255, 255, 34)

_KEYS = ("primary", "primary_dark", "primary_light", "primary_soft",
         "ink", "muted", "border", "page_bg", "card")


def _arrow_asset() -> str:
    """生成下拉箭头小图，供样式表引用。"""
    path = DATA_DIR / "ui_arrow.png"
    if not path.exists():
        size = 24
        img = QImage(size, size, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor("#98A2B3"), 2.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawLine(QPointF(7, 9), QPointF(12, 15))
        p.drawLine(QPointF(12, 15), QPointF(17, 9))
        p.end()
        try:
            img.save(str(path))
        except Exception:
            return ""
    return str(path).replace("\\", "/")


_ARROW = _arrow_asset()


def _hex_rgb(token: str):
    h = token.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) >= 8:
        h = h[:6]
    if len(h) != 6:
        return None
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return None


def _dark_surface_token(token: str, prop: str) -> str:
    """把旧浅色主题的填充 / 描边文字转换为深色表面；保留强调色。"""
    if not token.startswith("#"):
        return token
    rgb = _hex_rgb(token)
    if rgb is None:
        return token
    r, g, b = rgb
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    mx, mn = max(rgb), min(rgb)
    sat = (mx - mn) / 255.0
    is_border = "border" in prop
    if is_border:
        if lum >= 0.70:
            return "#303642" if (sat <= 0.30 or lum >= 0.90) else token
        return token
    if lum >= 0.90:
        return "#262b34" if sat > 0.06 and lum < 0.985 else "#1a1d24"
    if lum >= 0.80:
        return "#262b34" if sat <= 0.30 else token
    if lum >= 0.72:
        return "#303642" if sat <= 0.30 else token
    return token


def _dark_text_token(token: str) -> str:
    if not token.startswith("#"):
        return token
    rgb = _hex_rgb(token)
    if rgb is None:
        return token
    r, g, b = rgb
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    sat = (max(rgb) - min(rgb)) / 255.0
    if lum <= 0.34:
        return "#E8ECF3"
    if lum <= 0.68:
        if sat > 0.34:       # 保留成功/警告/强调文字色
            return token
        return "#98A4B5"
    return token


_RGBA_WHITE_RE = re.compile(
    r"rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*([0-9.]+)\s*\)")
_DECL_RE = re.compile(r"(?P<prop>[a-zA-Z-]+)\s*:\s*(?P<val>[^;{}]+)")
_HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def darken_css(sheet: str) -> str:
    """把界面里遗留的浅色样式自动转成深色（保留强调色与白字）。"""
    if not sheet or not isinstance(sheet, str):
        return sheet

    def _decl(m):
        prop = m.group("prop").lower()
        val = m.group("val")
        if prop == "color" or prop == "selection-color":
            return f"{prop}: " + _HEX_RE.sub(lambda h: _dark_text_token(h.group(0)), val)
        if prop in ("background", "background-color") or prop.startswith("border"):
            def _surf(h):
                return _dark_surface_token(h.group(0), prop)
            val = _HEX_RE.sub(_surf, val)

            def _rgba(mm):
                try:
                    a = float(mm.group(1))
                except ValueError:
                    return mm.group(0)
                alpha = a / 255.0 if a > 1 else a
                if alpha < 0.30:
                    return mm.group(0)   # 低透明度白色是高光 / hover，保留
                return f"rgba(30, 34, 42, {round(alpha, 2)})"
            val = _RGBA_WHITE_RE.sub(_rgba, val)
            val = re.sub(r"rgb\(\s*255\s*,\s*255\s*,\s*255\s*\)",
                         "rgb(30, 34, 42)", val)
            return f"{prop}: {val}"
        return m.group(0)

    return _DECL_RE.sub(_decl, sheet)


def build_qss(p=None) -> str:
    c = p or _CURRENT
    primary, dark, light = c["primary"], c["primary_dark"], c["primary_light"]
    soft, ink, muted = c["primary_soft"], c["ink"], c["muted"]
    border, page_bg, card = c["border"], c["page_bg"], c["card"]
    hover = QColor(primary).lighter(108).name()
    faint = QColor(primary).lighter(178).name()
    base = f"""
QWidget {{
    color: {ink};
    font-family: {FONT};
    font-size: 13px;
}}
QLabel {{ background: transparent; }}
QDialog, QMessageBox, QInputDialog {{ background: {card}; color: {ink}; }}
QMenu {{ background: {card}; color: {ink}; border: 1px solid {border}; }}
QMenu::item:selected {{ background: {soft}; color: {dark}; }}

#Card {{
    background: transparent;
    border: none;
    border-radius: 14px;
}}
#CardSoft {{
    background: transparent;
    border: none;
    border-radius: 14px;
}}
#Transparent {{ background: transparent; border: none; }}

QLabel#H1 {{ font-size: 21px; font-weight: 700; color: {ink}; }}
QLabel#H2 {{ font-size: 15px; font-weight: 700; color: {ink}; }}
QLabel#H3 {{ font-size: 13px; font-weight: 600; color: {ink}; }}
QLabel#Muted {{ color: {muted}; font-size: 12px; }}
QLabel#MutedSm {{ color: {muted}; font-size: 11px; }}
QLabel#Accent {{ color: {dark}; font-weight: 600; }}
QLabel#BigNumber {{ font-size: 19px; font-weight: 700; color: {ink}; }}
QLabel#HeroTitle {{ font-size: 26px; font-weight: 700; color: {ink}; }}
QLabel#HeroMeta {{ color: {muted}; font-size: 12px; }}

QPushButton {{
    border: none;
    outline: none;
}}
QPushButton#Primary {{
    background: {primary};
    color: #FFFFFF;
    font-weight: 700;
    font-size: 13.5px;
    border-radius: 14px;
    padding: 10px 22px;
}}
QPushButton#Primary:hover {{ background: {hover}; }}
QPushButton#Primary:pressed {{ background: {dark}; }}
QPushButton#Primary:disabled {{ background: {faint}; color: #FFFFFF; }}

QPushButton#Ghost {{
    background: {card};
    color: #4B5563;
    border: 1px solid #E3E8EF;
    border-radius: 10px;
    padding: 7px 16px;
    font-weight: 600;
}}
QPushButton#Ghost:hover {{ background: #FAFBFC; border-color: #D5DBE5; color: {ink}; }}
QPushButton#Ghost:disabled {{ color: #B6BEC9; border-color: #EEF1F5; background: #FCFCFD; }}
QPushButton#MiniGhost {{
    background: {card};
    color: #4B5563;
    border: 1px solid #E3E8EF;
    border-radius: 8px;
    padding: 0;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton#MiniGhost:hover {{ background: #FAFBFC; border-color: #D5DBE5; color: {ink}; }}

QPushButton#QuickTile {{
    background: rgba(255, 255, 255, 205);
    border: 1px solid #E3E8EF;
    border-radius: 14px;
    font-weight: 600;
}}
QPushButton#QuickTile:hover {{ background: #FFFFFF; border-color: {light}; }}
QPushButton#QuickTile:pressed {{ background: {soft}; border-color: {primary}; }}

QPushButton#Soft {{
    background: transparent;
    color: {muted};
    border-radius: 8px;
    padding: 5px 12px;
}}
QPushButton#Soft:hover {{ background: {soft}; color: {dark}; }}

QPushButton#NavItem {{
    background: transparent;
    color: #5B6472;
    border-radius: 10px;
    padding-left: 14px;
    text-align: left;
    font-size: 13.5px;
    font-weight: 600;
    min-height: 42px;
}}
QPushButton#NavItem:hover {{ background: #F4F6F9; color: {ink}; }}
QPushButton#NavItem:checked {{
    background: {soft};
    color: {dark};
}}

QPushButton#Tab {{
    background: transparent;
    color: {muted};
    border-radius: 8px;
    padding: 0 14px;
    min-height: 30px;
    font-weight: 600;
}}
QPushButton#Tab:hover {{ color: {ink}; }}
QPushButton#Tab:checked {{ background: {card}; color: {dark}; }}

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: {card};
    border: 1px solid #E3E8EF;
    border-radius: 10px;
    padding: 7px 12px;
    min-height: 22px;
    selection-background-color: {light};
    selection-color: #FFFFFF;
}}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {primary}; }}
QLineEdit:disabled {{ color: #B6BEC9; background: #FAFBFC; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{
    image: url({_ARROW});
    width: 14px;
    height: 14px;
    margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background: {card};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 4px;
    outline: none;
    selection-background-color: {soft};
    selection-color: {dark};
}}

QCheckBox {{
    color: {ink};
    spacing: 8px;
}}
QCheckBox::indicator {{
    width: 15px; height: 15px;
    border: 1px solid #4A5260;
    border-radius: 4px;
    background: {card};
}}
QCheckBox::indicator:hover {{ border-color: {primary}; }}
QCheckBox::indicator:checked {{ background: {primary}; border-color: {primary}; }}
QRadioButton {{ color: {ink}; spacing: 8px; }}

QProgressBar {{
    background: #EEF1F5;
    border: none;
    border-radius: 4px;
    height: 8px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 4px;
    background: {primary};
}}

QPlainTextEdit#Log {{
    background: #FBFCFD;
    color: #4B5563;
    border: 1px solid #EEF1F5;
    border-radius: 10px;
    padding: 10px;
    font-family: {MONO_FONT};
    font-size: 11.5px;
    selection-background-color: {soft};
    selection-color: {ink};
}}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

QScrollBar:vertical {{
    background: transparent; width: 8px; margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: #DCE1E9; border-radius: 4px; min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{ background: #C7CEDA; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}

QSlider::groove:horizontal {{
    height: 5px; background: #EAEDF2; border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: {primary};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {card}; width: 15px; height: 15px; margin: -5px 0;
    border-radius: 8px; border: 3px solid {primary};
}}

QToolTip {{
    background: #2B3441; color: #F5F7FA; border: none;
    border-radius: 8px; padding: 6px 10px;
}}
"""
    if GLASS:
        base += _glass_qss()
    return darken_css(base)


def _glass_qss() -> str:
    """灵动视效（液态玻璃）：明显半透的磨砂面板 + 光边 + 渐变按钮。"""
    c = _CURRENT
    primary, dark = c["primary"], c["primary_dark"]
    ink, muted = c["ink"], c["muted"]
    light = c["primary_light"]
    return f"""
QLineEdit, QComboBox, QSpinBox {{
    background: rgba(255,255,255,0.42);
    border: 1.5px solid rgba(255,255,255,0.85);
    border-radius: 12px;
    padding: 6px 10px;
    color: {ink};
    selection-background-color: {primary};
}}
QLineEdit:hover, QComboBox:hover {{
    background: rgba(255,255,255,0.62);
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1.5px solid {primary};
    background: rgba(255,255,255,0.78);
}}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {light}, stop:0.35 {primary}, stop:1 {dark});
    border: 1.5px solid rgba(255,255,255,0.72);
    border-radius: 13px;
    color: #FFFFFF;
    font-weight: 700;
}}
QPushButton#Primary:hover {{
    border: 1.5px solid #FFFFFF;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FFFFFF, stop:0.3 {light}, stop:1 {primary});
}}
QPushButton#Primary:pressed {{
    background: {dark};
}}
QPushButton#Soft, QPushButton#Ghost {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 rgba(255,255,255,0.86), stop:1 rgba(255,255,255,0.52));
    border: 1.2px solid rgba(255,255,255,0.92);
    border-radius: 12px;
    color: {ink};
}}
QPushButton#Soft:hover, QPushButton#Ghost:hover {{
    background: rgba(255,255,255,0.95);
    border: 1.2px solid {light};
}}
QListWidget {{
    background: rgba(255,255,255,0.42);
    border: 1.2px solid rgba(255,255,255,0.88);
    border-radius: 14px;
}}
QListWidget::item:selected {{
    background: rgba(255,255,255,0.75);
    color: {ink};
}}
QScrollBar::handle:vertical {{
    background: rgba(255,255,255,0.85);
    border-radius: 4px;
}}
QToolTip {{ border-radius: 10px; }}
QLabel#Muted, QLabel#MutedSm {{ color: {muted}; }}
"""


def set_glass(on: bool) -> bool:
    """开关深色灵动视效；卡片为半透明深色磨砂，可透出壁纸 / 柔光。"""
    global GLASS
    GLASS = bool(on)
    app = QApplication.instance()
    if app is not None:
        app.setStyleSheet(build_qss(_CURRENT))
        for w in app.allWidgets():
            try:
                w.update()
            except RuntimeError:
                pass
    return GLASS


QSS = build_qss()


def current_theme() -> str:
    return _CURRENT_NAME


def bg_colors():
    """按当前主题配色生成首页内置背景渐变的三段颜色 (顶 / 中 / 底)。

    没有自定义壁纸时，主窗口用这组颜色铺满背景，换主题即换背景。
    """
    # 深色模式：无壁纸时也是纯黑，不铺渐变 / 光斑
    return "#000000", "#000000", "#000000"


def theme_names():
    return [(k, v["label"]) for k, v in PALETTES.items()]


def resolve(color):
    """把基础配色里的颜色映射成当前主题下的颜色，其余原样返回。"""
    if color is None:
        return color
    s = str(color)
    base = PALETTES[DEFAULT_THEME]
    for k in _KEYS:
        if s.lower() == base[k].lower() and _CURRENT[k].lower() != s.lower():
            return _CURRENT[k]
    # 自绘卡片里遗留的浅色填充（#FFFFFF / #F3F5F8 / #E9EDF3 等）统一压成深色
    if s.startswith("#"):
        mapped = _dark_surface_token(s, "background")
        if mapped != s:
            return mapped
        # 边框色
        mapped = _dark_surface_token(s, "border")
        if mapped != s:
            return mapped
    return s


def _recolor_button_icons(old: dict, new: dict) -> None:
    """把已存在按钮的强调色图标从旧主题色重着色到新主题色。

    页面里大量图标是构造时用 make_icon(旧 PRIMARY_DARK) 生成的位图，
    只改模块变量 / 样式表不会影响它们；这里直接按像素把旧强调色替换掉。
    """
    pairs = []
    for k in ("primary", "primary_dark", "primary_light"):
        oc, nc = QColor(old[k]), QColor(new[k])
        if oc.rgb() != nc.rgb():
            pairs.append((oc.red(), oc.green(), oc.blue(), nc.red(), nc.green(), nc.blue()))
    if not pairs:
        return
    app = QApplication.instance()
    if app is None:
        return

    def recolor(icon):
        if icon.isNull():
            return None
        sizes = icon.availableSizes()
        if not sizes:
            return None
        changed = False
        out = QIcon()
        for sz in sizes:
            pm = icon.pixmap(sz)
            if pm.isNull():
                continue
            img = pm.toImage().convertToFormat(QImage.Format_ARGB32)
            w, h = img.width(), img.height()
            for y in range(h):
                for x in range(w):
                    argb = img.pixel(x, y)
                    a = (argb >> 24) & 0xFF
                    if not a:
                        continue
                    r, g, b = (argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF
                    for or_, og, ob, nr, ng, nb in pairs:
                        if abs(r - or_) <= 2 and abs(g - og) <= 2 and abs(b - ob) <= 2:
                            img.setPixel(x, y, (a << 24) | (nr << 16) | (ng << 8) | nb)
                            changed = True
                            break
            npm = QPixmap.fromImage(img)
            try:
                npm.setDevicePixelRatio(pm.devicePixelRatio())
            except Exception:
                pass
            out.addPixmap(npm)
        return out if changed else None

    for w in app.allWidgets():
        if not isinstance(w, QAbstractButton):
            continue
        try:
            icon = w.icon()
            if icon.isNull():
                continue
            new_icon = recolor(icon)
            if new_icon is not None:
                w.setIcon(new_icon)
                w.update()
        except Exception:
            continue


def _commit_palette(new: dict, name: str) -> None:
    """把一套配色写进全局令牌、全局样式表，并同步已加载模块与现存控件。"""
    global QSS, _CURRENT, PRIMARY, PRIMARY_DARK, PRIMARY_LIGHT, PRIMARY_SOFT
    global BORDER, INK, MUTED, CARD, PAGE_BG, _CURRENT_NAME

    old = dict(_CURRENT)
    _CURRENT = dict(new)
    _CURRENT_NAME = name

    PRIMARY = new["primary"]
    PRIMARY_DARK = new["primary_dark"]
    PRIMARY_LIGHT = new["primary_light"]
    PRIMARY_SOFT = new["primary_soft"]
    BORDER = new["border"]
    INK = new["ink"]
    MUTED = new["muted"]
    CARD = new["card"]
    PAGE_BG = new["page_bg"]
    QSS = build_qss(new)

    # 让后续新建的控件也拿到新配色（pages/main_window 里是 from ... import）
    import sys
    # 所有 ui.* 模块里 from .theme import PRIMARY / ... 的绑定都要同步，
    # 否则切换主题后重新构建的实例设置页 / 音乐页仍会沿用旧强调色（如绿色）。
    _attr_map = (("PRIMARY", "primary"), ("PRIMARY_DARK", "primary_dark"),
                 ("PRIMARY_LIGHT", "primary_light"), ("PRIMARY_SOFT", "primary_soft"),
                 ("BORDER", "border"), ("INK", "ink"), ("MUTED", "muted"),
                 ("PAGE_BG", "page_bg"), ("CARD", "card"))
    for mod_name, mod in list(sys.modules.items()):
        if mod is None or not (mod_name == "ui" or mod_name.startswith("ui.")):
            continue
        for attr, key in _attr_map:
            if hasattr(mod, attr):
                try:
                    setattr(mod, attr, new[key])
                except Exception:
                    pass

    app = QApplication.instance()
    if app is not None:
        app.setStyleSheet(QSS)
        tr = {}
        for k in _KEYS:
            if old[k].lower() != new[k].lower():
                tr[old[k].lower()] = new[k]
        if tr:
            for w in app.allWidgets():
                try:
                    ss = w.styleSheet()
                except RuntimeError:
                    continue
                if not ss:
                    continue
                low = ss.lower()
                if any(o in low for o in tr):
                    for o, n in tr.items():
                        ss = ss.replace(o, n).replace(o.upper(), n)
                    w.setStyleSheet(ss)
                w.update()
        # 位图图标不是样式表，单独将旧强调色像素替换成新强调色
        try:
            _recolor_button_icons(old, new)
        except Exception:
            pass


def set_theme(name: str) -> str:
    """切换内置配色：更新全局样式、已存在的内联样式与自绘控件。"""
    if name not in PALETTES:
        name = DEFAULT_THEME
    _commit_palette(dict(PALETTES[name]), name)
    return name


def _blend_white(c: QColor, t: float) -> QColor:
    return QColor(
        int(c.red() + (255 - c.red()) * t),
        int(c.green() + (255 - c.green()) * t),
        int(c.blue() + (255 - c.blue()) * t))


def palette_from_accent(rgb) -> dict:
    """由一个强调色 RGB 派生整套浅色卡片配色（深色文字保证弹窗可读）。"""
    base = QColor(int(rgb[0]), int(rgb[1]), int(rgb[2]))
    dark = base.darker(122)
    light = base.lighter(142)
    soft = _blend_white(base, 0.90)
    return _darken_palette({
        "label": "壁纸",
        "primary": base.name(),
        "primary_dark": dark.name(),
        "primary_light": light.name(),
        "primary_soft": soft.name(),
        "ink": "#1B2433",
        "muted": "#6B7686",
        "border": "#E7ECF2",
        "page_bg": "#F5F7FB",
        "card": "#FFFFFF",
        "swatch": base.name(),
    })


def accent_from_pixmap(pm):
    """从壁纸 Pixmap 提取一个有饱和度的主色（按饱和度加权）；提取不到返回 None。"""
    if pm is None or pm.isNull():
        return None
    try:
        from PIL import Image
        qimg = pm.toImage().convertToFormat(QImage.Format_RGBA8888)
        w, h = qimg.width(), qimg.height()
        data = bytes(qimg.bits())
        img = Image.frombytes("RGBA", (w, h), data).convert("RGB")
        img = img.resize((40, 40))
        px = list(img.getdata())
        rs = gs = bs = ws = 0.0
        for r, g, b in px:
            mx, mn = max(r, g, b), min(r, g, b)
            s = 0 if mx == 0 else (mx - mn) / mx
            l = mx / 255
            if s > 0.16 and 0.16 < l < 0.94:
                rs += r * s
                gs += g * s
                bs += b * s
                ws += s
        if ws <= 0:
            return None
        r = int(rs / ws)
        g = int(gs / ws)
        b = int(bs / ws)
        # 主色偏暗时提亮一档，保证浅色卡片上的强调色看得清
        if max(r, g, b) < 96:
            r, g, b = min(255, int(r * 1.6 + 40)), min(255, int(g * 1.6 + 40)), min(255, int(b * 1.6 + 40))
        return (r, g, b)
    except Exception:
        return None


def apply_accent(rgb, name: str = "wallpaper") -> None:
    """按壁纸主色联动整套配色（无壁纸时由调用方回落到内置主题）。"""
    if not rgb:
        return
    _commit_palette(palette_from_accent(rgb), name)


def with_shadow(widget, blur=18, dy=3, color=(120, 132, 150, 26)):
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(QColor(*color))
    widget.setGraphicsEffect(eff)
    return eff


@lru_cache(maxsize=512)
def _make_icon_cached(name: str, color: str, size: int) -> QIcon:
    ss = 3
    pm = QPixmap(size * ss, size * ss)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(ss, ss)
    pen = QPen(QColor(color))
    pen.setWidthF(1.7)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    s = size
    c = s / 2

    if name == "play":
        path = QPainterPath()
        path.moveTo(s * 0.34, s * 0.2)
        path.lineTo(s * 0.82, c)
        path.lineTo(s * 0.34, s * 0.8)
        path.closeSubpath()
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawPath(path)
    elif name == "pause":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(s * 0.3, s * 0.2, s * 0.14, s * 0.6), 1.6, 1.6)
        p.drawRoundedRect(QRectF(s * 0.56, s * 0.2, s * 0.14, s * 0.6), 1.6, 1.6)
    elif name == "prev":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(s * 0.2, s * 0.22, s * 0.09, s * 0.56), 1, 1)
        path = QPainterPath()
        path.moveTo(s * 0.8, s * 0.2)
        path.lineTo(s * 0.8, s * 0.8)
        path.lineTo(s * 0.36, c)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "next":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(s * 0.71, s * 0.22, s * 0.09, s * 0.56), 1, 1)
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.2)
        path.lineTo(s * 0.2, s * 0.8)
        path.lineTo(s * 0.64, c)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "fullscreen":
        m = s * 0.18
        l = s * 0.16
        # 左上 / 右上 / 左下 / 右下 四个角
        for x0, y0, dx, dy in (
                (m, m, 1, 1), (s - m, m, -1, 1),
                (m, s - m, 1, -1), (s - m, s - m, -1, -1)):
            p.drawLine(QPointF(x0, y0), QPointF(x0 + dx * l, y0))
            p.drawLine(QPointF(x0, y0), QPointF(x0, y0 + dy * l))
    elif name == "download":
        p.drawLine(QPointF(c, s * 0.18), QPointF(c, s * 0.62))
        p.drawLine(QPointF(c, s * 0.62), QPointF(s * 0.3, s * 0.38))
        p.drawLine(QPointF(c, s * 0.62), QPointF(s * 0.7, s * 0.38))
        p.drawLine(QPointF(s * 0.22, s * 0.82), QPointF(s * 0.78, s * 0.82))
    elif name == "tasks":
        for i in range(3):
            y = s * (0.27 + i * 0.23)
            p.drawEllipse(QPointF(s * 0.25, y), s * 0.045, s * 0.045)
            p.drawLine(QPointF(s * 0.4, y), QPointF(s * 0.8, y))
    elif name == "mods":
        r = s * 0.15
        gap = s * 0.06
        box = (s - 2 * gap - 2 * r) / 2
        for i in range(2):
            for j in range(2):
                x = r + i * (box + gap)
                y = r + j * (box + gap)
                p.setBrush(QColor(color))
                p.setPen(Qt.NoPen)
                p.drawRoundedRect(QRectF(x, y, box, box), 2.4, 2.4)
    elif name == "java":
        p.drawRoundedRect(QRectF(s * 0.2, s * 0.38, s * 0.46, s * 0.34), 4, 4)
        p.drawLine(QPointF(s * 0.66, s * 0.46), QPointF(s * 0.82, s * 0.52))
        p.drawLine(QPointF(s * 0.82, s * 0.52), QPointF(s * 0.66, s * 0.62))
        p.drawLine(QPointF(s * 0.18, s * 0.82), QPointF(s * 0.8, s * 0.82))
        p.drawLine(QPointF(s * 0.36, s * 0.14), QPointF(s * 0.32, s * 0.26))
        p.drawLine(QPointF(s * 0.52, s * 0.14), QPointF(s * 0.48, s * 0.26))
    elif name == "settings":
        p.drawEllipse(QPointF(c, c), s * 0.16, s * 0.16)
        import math
        for i in range(8):
            a = math.pi * 2 * i / 8
            p.drawLine(QPointF(c + math.cos(a) * s * 0.26, c + math.sin(a) * s * 0.26),
                       QPointF(c + math.cos(a) * s * 0.38, c + math.sin(a) * s * 0.38))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(c, c), s * 0.34, s * 0.34)
    elif name == "close":
        p.drawLine(QPointF(s * 0.3, s * 0.3), QPointF(s * 0.7, s * 0.7))
        p.drawLine(QPointF(s * 0.7, s * 0.3), QPointF(s * 0.3, s * 0.7))
    elif name == "min":
        p.drawLine(QPointF(s * 0.28, c), QPointF(s * 0.72, c))
    elif name == "folder":
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.34, s * 0.68, s * 0.42), 3, 3)
        p.drawLine(QPointF(s * 0.16, s * 0.34), QPointF(s * 0.36, s * 0.2))
        p.drawLine(QPointF(s * 0.36, s * 0.2), QPointF(s * 0.5, s * 0.34))
    elif name == "search":
        p.drawEllipse(QPointF(s * 0.44, s * 0.44), s * 0.24, s * 0.24)
        p.drawLine(QPointF(s * 0.62, s * 0.62), QPointF(s * 0.8, s * 0.8))
    elif name in ("chevron_left", "chevron_right"):
        if name == "chevron_left":
            a, b = s * 0.62, s * 0.42
        else:
            a, b = s * 0.42, s * 0.62
        p.drawLine(QPointF(a, s * 0.26), QPointF(b, s * 0.5))
        p.drawLine(QPointF(b, s * 0.5), QPointF(a, s * 0.74))
    elif name == "globe":
        p.drawEllipse(QPointF(c, c), s * 0.31, s * 0.31)
        p.drawEllipse(QPointF(c, c), s * 0.13, s * 0.31)
        p.drawLine(QPointF(s * 0.19, c), QPointF(s * 0.81, c))
    elif name == "user":
        p.drawEllipse(QPointF(c, s * 0.36), s * 0.16, s * 0.16)
        path = QPainterPath()
        path.moveTo(s * 0.2, s * 0.82)
        path.cubicTo(s * 0.22, s * 0.56, s * 0.78, s * 0.56, s * 0.8, s * 0.82)
        p.drawPath(path)
    elif name == "pack":
        p.drawRoundedRect(QRectF(s * 0.18, s * 0.28, s * 0.64, s * 0.48), 3, 3)
        p.drawLine(QPointF(s * 0.18, s * 0.44), QPointF(s * 0.82, s * 0.44))
        p.drawLine(QPointF(c, s * 0.44), QPointF(c, s * 0.76))
    elif name == "instance":
        # 叠放的版本卡片
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.24, s * 0.68, s * 0.2), 2.5, 2.5)
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.56, s * 0.68, s * 0.2), 2.5, 2.5)
        p.drawEllipse(QPointF(s * 0.29, s * 0.34), s * 0.035, s * 0.035)
        p.drawEllipse(QPointF(s * 0.29, s * 0.66), s * 0.035, s * 0.035)
    elif name == "world":
        # 存档：方框地图 + 小山/定位点
        p.drawRoundedRect(QRectF(s * 0.16, s * 0.2, s * 0.68, s * 0.6), 3, 3)
        p.drawLine(QPointF(s * 0.18, s * 0.68), QPointF(s * 0.4, s * 0.46))
        p.drawLine(QPointF(s * 0.4, s * 0.46), QPointF(s * 0.55, s * 0.61))
        p.drawLine(QPointF(s * 0.55, s * 0.61), QPointF(s * 0.67, s * 0.5))
        p.drawLine(QPointF(s * 0.67, s * 0.5), QPointF(s * 0.82, s * 0.68))
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.66, s * 0.35), s * 0.06, s * 0.06)
    elif name == "music":
        # 双音符
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(s * 0.29, s * 0.74), s * 0.14, s * 0.11)
        p.drawEllipse(QPointF(s * 0.69, s * 0.66), s * 0.14, s * 0.11)
        p.setBrush(Qt.NoBrush)
        p.setPen(pen)
        p.drawLine(QPointF(s * 0.43, s * 0.74), QPointF(s * 0.43, s * 0.22))
        p.drawLine(QPointF(s * 0.83, s * 0.66), QPointF(s * 0.83, s * 0.16))
        p.drawLine(QPointF(s * 0.43, s * 0.22), QPointF(s * 0.83, s * 0.16))
    elif name == "refresh":
        p.drawArc(QRectF(s * 0.2, s * 0.2, s * 0.6, s * 0.6), 60 * 16, 280 * 16)
        p.drawLine(QPointF(s * 0.45, s * 0.12), QPointF(s * 0.74, s * 0.19))
        p.drawLine(QPointF(s * 0.74, s * 0.19), QPointF(s * 0.76, s * 0.46))
    elif name == "ai":
        # 四角星 + 小点，代表 AI
        p.drawLine(QPointF(c, s * 0.16), QPointF(c, s * 0.54))
        p.drawLine(QPointF(s * 0.16, c), QPointF(s * 0.54, c))
        p.drawLine(QPointF(s * 0.3, s * 0.3), QPointF(s * 0.4, s * 0.4))
        p.drawLine(QPointF(s * 0.4, s * 0.3), QPointF(s * 0.3, s * 0.4))
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(s * 0.74, s * 0.72), s * 0.1, s * 0.1)
    p.end()
    pm.setDevicePixelRatio(ss)
    return QIcon(pm)


def make_icon(name: str, color: str = None, size: int = 20) -> QIcon:
    """获取缓存图标；默认颜色先解析再进缓存，避免主题切换后拿到旧色。"""
    return _make_icon_cached(name, color or PRIMARY, size)


class Card(QFrame):
    """自绘卡片：不依赖样式表，父容器的 background 设置不会影响它。"""

    def __init__(self, parent=None, soft=False, shadow=False, radius=14,
                 fill=None, border=None):
        super().__init__(parent)
        self.radius = radius
        self._fill = QColor(resolve(fill or ("#FBFCFE" if soft else "#FFFFFF")))
        self._border = QColor(resolve(border if border is not None else
                                      ("#EFF2F7" if soft else BORDER)))
        self.setObjectName("CardSoft" if soft else "Card")
        # 关掉样式表铺的直角底色/描边：背景和边框完全由 paintEvent 的圆角路径绘制，
        # 否则 QSS 的方形 background 会在四个圆角处露白，把圆角填平成直角。
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setAutoFillBackground(False)
        # 只清掉卡片自身的 QSS 背景，不能写成裸声明——否则会级联覆盖子控件，
        # 导致卡片里的 Primary 按钮被铺成白底白字。
        self.setStyleSheet("#Card, #CardSoft { background: transparent; border: none; }")
        self._hover = 0.0
        self._hover_anim = None
        if shadow:
            with_shadow(self, blur=16, dy=2, color=(120, 132, 150, 22))

    # PCL MyCard 悬停阴影淡入淡出：进入 100ms、离开 200ms
    def _animate_hover(self, target, duration):
        if not self.isEnabled():
            return
        cur = float(getattr(self, "_hover", 0.0) or 0.0)
        old = getattr(self, "_hover_anim", None)
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        if abs(cur - target) < 0.005:
            self._hover = float(target)
            self.update()
            return
        anim = QVariantAnimation(self)
        anim.setStartValue(cur)
        anim.setEndValue(float(target))
        anim.setDuration(int(duration))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(self._set_hover)
        self._hover_anim = anim
        anim.start()

    def _set_hover(self, value):
        try:
            self._hover = float(value)
        except (TypeError, ValueError):
            self._hover = 0.0
        self.update()

    def enterEvent(self, event):  # noqa: N802
        self._animate_hover(1.0, 100)
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self._animate_hover(0.0, 220)
        super().leaveEvent(event)

    @property
    def fill(self):
        return self._fill

    @property
    def border(self):
        return self._border

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        if GLASS:
            # 底色：更通透的半透玻璃，让后面模糊的壁纸/光斑透出来
            # 深色半透明磨砂：透出壁纸 / 静态柔光，又不影响浅色文字阅读
            col = QLinearGradient(r.topLeft(), r.bottomRight())
            base_tint = QColor(_CURRENT["primary_soft"])
            c0 = QColor(38, 44, 57, 196)
            c1 = QColor(23, 27, 37, 172)
            c2 = QColor(base_tint.red(), base_tint.green(), base_tint.blue(), 188)
            col.setColorAt(0.0, c0)
            col.setColorAt(0.5, c1)
            col.setColorAt(1.0, c2)
            p.fillPath(path, col)

            # 左上角轻微高光
            gloss = QLinearGradient(r.topLeft(), QPointF(r.center().x(), r.center().y()))
            g0 = QColor(255, 255, 255, 34)
            g1 = QColor(255, 255, 255, 0)
            gloss.setColorAt(0.0, g0)
            gloss.setColorAt(1.0, g1)
            p.fillPath(path, gloss)

            # 底部一层很淡的反光，增加玻璃厚度感
            sheen = QLinearGradient(QPointF(r.center().x(), r.bottom()), r.bottomRight())
            s0 = QColor(255, 255, 255, 16)
            s1 = QColor(255, 255, 255, 0)
            sheen.setColorAt(0.0, s0)
            sheen.setColorAt(1.0, s1)
            p.fillPath(path, sheen)

            # 细亮边 + 内描线
            p.setPen(QPen(QColor(255, 255, 255, 66), 1.3))
            p.drawPath(path)
            inner = QPainterPath()
            ir = r.adjusted(2.2, 2.2, -2.2, -2.2)
            inner.addRoundedRect(ir, max(2.0, self.radius - 2.2), max(2.0, self.radius - 2.2))
            p.setPen(QPen(QColor(255, 255, 255, 24), 1))
            p.drawPath(inner)
            h = float(getattr(self, "_hover", 0.0) or 0.0)
            if h > 0.01:
                # 悬停：玻璃表面轻微提亮 + 亮边（PCL MyCard 的阴影动画）
                p.fillPath(path, QColor(255, 255, 255, int(16 * h)))
                p.setPen(QPen(QColor(255, 255, 255, int(58 * h)), 1.2))
                p.drawPath(path)
            p.end()
            return
        p.fillPath(path, self._fill)
        if self._border and self._border.alpha():
            p.setPen(QPen(self._border, 1))
            p.drawPath(path)
        h = float(getattr(self, "_hover", 0.0) or 0.0)
        if h > 0.01:
            p.fillPath(path, QColor(255, 255, 255, int(10 * h)))
            p.setPen(QPen(QColor(255, 255, 255, int(54 * h)), 1.1))
            p.drawPath(path)
        p.end()


def make_clickable_card(card, on_click, tip="点击卡片查看详情并选择版本"):
    """让整张卡片可单击：标签放行鼠标事件，按钮（如“译”）仍然可点。"""
    card.setCursor(Qt.PointingHandCursor)
    card.setToolTip(tip)
    for child in card.findChildren(QLabel):
        child.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def _release(event):
        if event.button() == Qt.LeftButton:
            on_click()
        QFrame.mouseReleaseEvent(card, event)

    card.mouseReleaseEvent = _release


class GlassPanel(QFrame):
    """PCL-Living-Fork 风格的玻璃面板。

    与 Card 不同，它不跟随“灵动视效”开关，颜色由调用方固定，专门用于
    主窗口外壳（导航轨 / 二级侧栏 / 页面底板）。半透明填充叠在已经模糊的
    壁纸背景上，做出磨砂玻璃的效果。
    """

    def __init__(self, parent=None, radius=14, fill=None, border=None,
                 highlight=0.10, shadow=False):
        super().__init__(parent)
        self.radius = radius
        self._fill = QColor(fill) if fill is not None else QColor(GLASS_PANEL_FILL)
        self._border = QColor(border) if border is not None else QColor(GLASS_PANEL_BORDER)
        self._highlight = max(0.0, min(1.0, float(highlight)))
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setAutoFillBackground(False)
        self.setFrameShape(QFrame.NoFrame)
        if shadow:
            with_shadow(self, blur=22, dy=3, color=(0, 0, 0, 48))

    @property
    def fill(self):
        return self._fill

    @property
    def border(self):
        return self._border

    def set_colors(self, fill=None, border=None):
        if fill is not None:
            self._fill = QColor(fill)
        if border is not None:
            self._border = QColor(border)
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.6, 0.6, -0.6, -0.6)
        path = QPainterPath()
        path.addRoundedRect(r, self.radius, self.radius)
        p.fillPath(path, self._fill)
        if self._highlight > 0:
            g = QLinearGradient(r.topLeft(), QPointF(r.center().x(), r.top() + r.height() * 0.62))
            g.setColorAt(0.0, QColor(255, 255, 255, int(255 * self._highlight)))
            g.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.fillPath(path, g)
        if self._border.alpha():
            p.setPen(QPen(self._border, 1.0))
            p.drawPath(path)
        p.end()


class GlassBlobs(QWidget):
    """灵动视效的背景柔光：静态缓存，可整体关闭。

    背景光斑原来每 33ms 就重画一次整窗 6 个径向渐变；即使降到 10 FPS，
    在全屏透明窗口里重绘一次也会把整窗合成一遍，常驻占用明显。现在改为
    静态柔光背景，只在窗口出现 / 尺寸或主题变化时生成一次，不再持续重绘。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self._t = 0.0
        self._cache = None
        self._cache_key = None
        self._cache_dirty = True
        self.enabled = True

    def set_active(self, on):
        self.enabled = bool(on)
        if on and GLASS:
            self.show()
        else:
            self.hide()
        self._cache_dirty = True
        self.update()

    def invalidate(self):
        self._cache = None
        self._cache_key = None
        self._cache_dirty = True
        self.update()

    def resizeEvent(self, event):  # noqa: N802
        self._cache = None
        self._cache_key = None
        self._cache_dirty = True
        super().resizeEvent(event)

    def _build_cache(self):
        w, h = max(1, self.width()), max(1, self.height())
        cw, ch = max(1, w // 4), max(1, h // 4)
        cache = QPixmap(cw, ch)
        cache.fill(Qt.transparent)
        p = QPainter(cache)
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(cw / float(w), ch / float(h))
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 16, 16)
        p.setClipPath(clip)

        primary = QColor(_CURRENT["primary"])
        light = QColor(_CURRENT["primary_light"])
        deep = QColor(_CURRENT["primary_dark"])
        white = QColor(255, 255, 255)
        t = self._t
        blobs = (
            # (x, y, 半径系数, 颜色, 中心透明度)
            (0.30 + 0.18 * math.sin(t * 0.85),
             0.18 + 0.16 * math.cos(t * 1.05), 0.90, primary, 132),
            (0.76 + 0.14 * math.cos(t * 0.65 + 1.2),
             0.82 + 0.12 * math.sin(t * 0.78 + 0.4), 0.82, light, 182),
            (0.58 + 0.16 * math.sin(t * 0.52 + 2.3),
             0.32 + 0.14 * math.cos(t * 0.61 + 1.7), 0.66, white, 150),
            (0.10 + 0.13 * math.cos(t * 0.72 + 0.9),
             0.76 + 0.14 * math.sin(t * 0.57 + 2.1), 0.70, deep, 88),
            (0.90 + 0.11 * math.sin(t * 0.47 + 3.1),
             0.12 + 0.11 * math.cos(t * 0.55 + 2.7), 0.58, white, 120),
            (0.46 + 0.20 * math.sin(t * 0.38 + 4.2),
             0.62 + 0.18 * math.cos(t * 0.42 + 0.6), 0.74, primary, 82),
        )
        for fx, fy, fr, col, alpha in blobs:
            cx, cy = fx * w, fy * h
            rad = max(w, h) * fr
            g = QRadialGradient(cx, cy, rad)
            c0 = QColor(col)
            c0.setAlpha(alpha)
            c1 = QColor(col)
            c1.setAlpha(int(alpha * 0.45))
            c2 = QColor(col)
            c2.setAlpha(0)
            g.setColorAt(0.0, c0)
            g.setColorAt(0.55, c1)
            g.setColorAt(1.0, c2)
            p.fillRect(QRectF(0, 0, w, h), g)
        p.end()
        return cache

    def paintEvent(self, event):  # noqa: N802
        if not GLASS or not self.enabled:
            return
        w, h = max(1, self.width()), max(1, self.height())
        key = (w, h, _CURRENT.get("primary"), _CURRENT.get("primary_light"),
               _CURRENT.get("primary_dark"))
        if self._cache is None or self._cache_dirty or self._cache_key != key:
            self._cache = self._build_cache()
            self._cache_key = key
            self._cache_dirty = False
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.drawPixmap(self.rect(), self._cache, self._cache.rect())
        p.end()


class GradientCard(QFrame):
    """首页主卡：白底 + 右上角一层极淡的强调色晕染。"""

    def __init__(self, parent=None, c1="#FFF7FA", c2="#FDF0F5"):
        super().__init__(parent)
        self.c1 = QColor(resolve(c1))
        self.c2 = QColor(resolve(c2))
        self.radius = 20

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)
        p.fillPath(path, QColor("#FFFFFF"))
        grad = QLinearGradient(rect.topRight(), rect.bottomLeft())
        grad.setColorAt(0, self.c2)
        grad.setColorAt(0.75, self.c1)
        grad.setColorAt(1, QColor("#FFFFFF"))
        p.fillPath(path, grad)
        p.setPen(QPen(QColor(BORDER), 1))
        p.drawPath(path)
        p.end()


class Avatar(QLabel):
    """头像：有皮肤图就画玩家头部，否则画昵称首字母。"""

    def __init__(self, text="S", size=44, parent=None):
        super().__init__(parent)
        self._text = (text or "S")[:1].upper()
        self._pix = None
        self._size = size
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignCenter)

    def setText_initial(self, text):
        self._text = (text or "S")[:1].upper()
        self.update()

    def set_pixmap_path(self, path):
        pm = QPixmap(path) if path else QPixmap()
        self._pix = None if pm.isNull() else pm
        self.update()

    def clear_pixmap(self):
        self._pix = None
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect())
        # 正方形头像：圆角幅度和卡片协调，避免直角太硬
        r = max(6.0, rect.width() * 0.22)
        circle = QPainterPath()
        circle.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), r, r)
        if self._pix is not None:
            p.save()
            p.setClipPath(circle)
            dpr = float(self.devicePixelRatioF() or 1.0)
            w = max(1, int(round(rect.width() * dpr)))
            h = max(1, int(round(rect.height() * dpr)))
            pm = self._pix.scaled(w, h, Qt.KeepAspectRatioByExpanding,
                                  Qt.SmoothTransformation)
            pm.setDevicePixelRatio(dpr)
            # 居中绘制（原实现按左上角贴 2 倍图，等于把脸裁掉了只剩左上角）
            p.drawPixmap(QPointF(rect.center().x() - pm.width() / dpr / 2,
                                 rect.center().y() - pm.height() / dpr / 2), pm)
            p.restore()
            p.setPen(QPen(QColor(PRIMARY_LIGHT), 1.4))
            p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), r, r)
            p.end()
            return
        p.setBrush(QColor(PRIMARY_SOFT))
        p.setPen(QPen(QColor(resolve("#F6D6E3")), 1))
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), r, r)
        p.setPen(QColor(PRIMARY_DARK))
        f = QFont(ui_font_name())
        f.setPixelSize(int(rect.height() * 0.4))
        f.setBold(True)
        p.setFont(f)
        p.drawText(rect, Qt.AlignCenter, self._text)
        p.end()


class Badge(QLabel):
    def __init__(self, text="", kind="pink", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(20)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.set_kind(kind)

    def set_kind(self, kind):
        styles = {
            "pink": f"background:{PRIMARY_SOFT}; color:{PRIMARY_DARK}; border-radius:6px; padding:0 8px; font-size:11px; font-weight:600;",
            "green": "background:#EAF7EF; color:#2F9E62; border-radius:6px; padding:0 8px; font-size:11px; font-weight:600;",
            "gray": "background:#F3F5F8; color:#78828F; border-radius:6px; padding:0 8px; font-size:11px; font-weight:600;",
            "white": f"background:#FFFFFF; color:{PRIMARY_DARK}; border:1px solid #E9EDF3; border-radius:6px; padding:0 8px; font-size:11px; font-weight:600;",
        }
        self.setStyleSheet(styles.get(kind, styles["pink"]))


class HLine(QFrame):
    def __init__(self, color="#EFF2F7", parent=None):
        super().__init__(parent)
        self.setFixedHeight(1)
        self.setStyleSheet(f"background:{resolve(color)}; border:none;")


def vspace(h=8):
    w = QWidget()
    w.setFixedHeight(h)
    w.setStyleSheet("background: transparent;")
    return w


def hspace(w=8):
    x = QWidget()
    x.setFixedWidth(w)
    x.setStyleSheet("background: transparent;")
    return x


def label(text, obj="", wrap=False):
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    if wrap:
        lb.setWordWrap(True)
    return lb


def icon_button(name, color=None, size=18, text="", obj="Soft", tip=""):
    btn = QPushButton(text)
    btn.setObjectName(obj)
    btn.setIcon(make_icon(name, color or PRIMARY, size))
    btn.setCursor(Qt.PointingHandCursor)
    if tip:
        btn.setToolTip(tip)
    return btn


def bounce_button(btn):
    """按压时轻微缩暗，再回弹恢复（PCL MyButton 的按压反馈）。

    使用 QGraphicsOpacityEffect 实现；QGraphicsScale 不是 QGraphicsEffect，
    不能直接塞给 setGraphicsEffect。按压期间已有未结束的动画会被替换。
    """
    if btn is None:
        return
    try:
        old = getattr(btn, "_bounce_anim", None)
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        eff = QGraphicsOpacityEffect(btn)
        btn.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", btn)
        anim.setDuration(270)
        anim.setStartValue(1.0)
        anim.setKeyValueAt(0.22, 0.62)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutBack)
        btn._bounce_anim = anim
        anim.start()
    except Exception:
        pass


def add_press_bounce(btn):
    """给按钮安装一次按压回弹（全局过滤器会对未安装的按钮自动补上）。"""
    if getattr(btn, "_press_bounce_installed", False):
        return
    btn._press_bounce_installed = True
    btn.pressed.connect(lambda b=btn: bounce_button(b))


# 所有页面统一的深色模式：拦截之后任何 QWidget.setStyleSheet 的浅色字面量。
# 首页的浅色「启动游戏」按钮通过 _keep_light_style 显式豁免。
_orig_qwidget_setstylesheet = QWidget.setStyleSheet


def _dark_setstylesheet(self, sheet):
    try:
        if (isinstance(sheet, str) and sheet
                and not getattr(self, "_keep_light_style", False)):
            sheet = darken_css(sheet)
    except Exception:
        pass
    return _orig_qwidget_setstylesheet(self, sheet)


QWidget.setStyleSheet = _dark_setstylesheet