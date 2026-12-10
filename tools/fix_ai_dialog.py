"""修 ai_dialog 的图标名和多余导入。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "ui" / "ai_dialog.py"
t = p.read_text("utf-8")
t = t.replace('make_icon("spark", _theme.PRIMARY_DARK, 18)',
              'make_icon("ai", _theme.PRIMARY_DARK, 18)')
t = t.replace('from .theme import PRIMARY_DARK, Card, label, make_icon',
              'from .theme import label, make_icon')
t = t.replace('from core.config import VERSION\n', '')
p.write_text(t, "utf-8")
print("ai_dialog 已修正")
