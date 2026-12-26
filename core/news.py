"""PCL2 新闻主页：抓取/解析 HomepageBuilder 生成的 News.xaml。

数据来源：Light-Beacon/PCL2-NewsHomepage（generated 分支的 generated/News.xaml）。
这里不执行 XAML，只做安全的只读解析：取 FlowDocument 的文字/链接/图片，
转成 Qt 富文本 HTML，供首页新闻面板显示。原始内容遵循 CC BY-NC-SA 4.0。
"""
import hashlib
import html
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .config import DATA_DIR

NEWS_URL = ("https://raw.githubusercontent.com/Light-Beacon/PCL2-NewsHomepage/"
            "generated/generated/News.xaml")
SOURCE_URL = "https://github.com/Light-Beacon/PCL2-NewsHomepage"
FEEDBACK_URL = "https://github.com/Light-Beacon/PCL2-NewsHomepage/issues/new/choose"
UA = "JiaMCL/1.14 (+https://github.com/Light-Beacon/PCL2-NewsHomepage)"


def _asset_path(name):
    base = getattr(sys, "_MEIPASS", None)
    if not base:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


_BUNDLED = Path(_asset_path("pcl_news_cache.xaml"))
_CACHE = Path(DATA_DIR) / "news_cache.xaml"
_IMAGE_CACHE = Path(DATA_DIR) / "news_images"


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _flat(text):
    return re.sub(r"\s+", " ", str(text or ""))


def _esc(text):
    return html.escape(_flat(text), quote=False)


def _inline(el):
    """把段落里的行内控件转成简单 HTML（链接、加粗、换行）。"""
    out = []
    if el.text:
        out.append(_esc(el.text))
    for c in el:
        name = _local(c.tag)
        if name == "LineBreak":
            out.append("<br>")
        elif name == "MyTextButton":
            label = _inline(c).strip() or _esc(c.attrib.get("Text") or "")
            url = str(c.attrib.get("EventData") or "").strip()
            if label and url.startswith(("http://", "https://")):
                out.append(f'<a href="{html.escape(url, quote=True)}">{label}</a>')
            elif label:
                out.append(label)
        elif name == "Bold":
            inner = _inline(c)
            if inner:
                out.append(f"<b>{inner}</b>")
        elif name == "Italic":
            inner = _inline(c)
            if inner:
                out.append(f"<i>{inner}</i>")
        elif name == "Underline":
            out.append(_inline(c))
        elif name in ("MyImage", "Image"):
            pass
        else:
            out.append(_inline(c))
        if c.tail:
            out.append(_esc(c.tail))
    return "".join(out)


def _blocks(el):
    """把 FlowDocument 块级内容转成 Qt 能渲染的简单 HTML。"""
    out = []
    for c in el:
        name = _local(c.tag)
        if name == "Paragraph":
            inner = _inline(c).strip()
            if not inner:
                continue
            style = str(c.attrib.get("Style") or "")
            if "H1" in style:
                out.append(f'<p style="font-size:17px;font-weight:700;">{inner}</p>')
            elif "H2" in style:
                out.append(f'<p style="font-size:15px;font-weight:700;margin-top:10px;">{inner}</p>')
            elif "H3" in style:
                out.append(f'<p style="font-size:14px;font-weight:600;">{inner}</p>')
            else:
                out.append(f'<p style="margin:6px 0;">{inner}</p>')
        elif name == "List":
            items = []
            for li in c:
                if _local(li.tag) != "ListItem":
                    continue
                inner = []
                for part in li:
                    if _local(part.tag) == "Paragraph":
                        s = _inline(part).strip()
                        if s:
                            inner.append(s)
                if not inner:
                    s = _inline(li).strip()
                    if s:
                        inner.append(s)
                if inner:
                    items.append("<li>" + "<br>".join(inner) + "</li>")
            if items:
                out.append('<ul style="margin-top:4px;margin-bottom:6px;">'
                           + "".join(items) + "</ul>")
        elif name in ("FlowDocument", "FlowDocumentScrollViewer", "StackPanel",
                      "Border", "Grid", "ScrollViewer"):
            out.append(_blocks(c))
        elif name == "TextBlock":
            inner = _inline(c).strip()
            if inner:
                out.append(f'<p style="margin:4px 0;">{inner}</p>')
        else:
            out.append(_blocks(c))
    return "".join(out)


def _all_text(el):
    return _flat(_inline(el))


def parse_news_xaml(text):
    """返回 {welcome, commit, cards:[{title, html, image, fallback, version, updated, links}], cached}。"""
    if not text or not str(text).strip():
        raise ValueError("新闻内容为空")
    root = ET.fromstring(str(text).lstrip("\ufeff"))
    cards = []
    welcome = ""
    for ch in root:
        if _local(ch.tag) != "MyCard":
            continue
        title = str(ch.attrib.get("Title") or "").strip()
        flow = next((x for x in ch.iter() if _local(x.tag) == "FlowDocument"), None)
        body_html = _blocks(flow) if flow is not None else ""
        links = []
        for it in ch.iter():
            if _local(it.tag) == "MyListItem":
                t = str(it.attrib.get("Title") or "").strip()
                info = str(it.attrib.get("Info") or "").strip()
                url = str(it.attrib.get("EventData") or "").strip()
                if t:
                    links.append({"title": t, "info": info, "url": url})
        if not title:
            text_all = _all_text(ch)
            if "欢迎使用新闻主页" in text_all and not links:
                welcome = "📰 欢迎使用新闻主页"
                continue
            if links:
                cards.append({"title": "", "html": "", "image": "", "fallback": "",
                              "version": "", "updated": "", "links": links})
            continue
        if not body_html and not links and "新闻主页" in _all_text(ch) and not title:
            continue
        images = []
        fallback = ""
        for im in ch.iter():
            if _local(im.tag) == "MyImage":
                src = str(im.attrib.get("Source") or "").strip()
                fb = str(im.attrib.get("FallbackSource") or "").strip()
                if src.startswith(("http://", "https://")):
                    images.append(src)
                if not fallback and fb.startswith(("http://", "https://")):
                    fallback = fb
        version = ""
        updated = ""
        for tb in ch.iter():
            if _local(tb.tag) != "TextBlock":
                continue
            st = str(tb.attrib.get("Style") or "")
            tx = str(tb.attrib.get("Text") or "").strip()
            if not version and "VersionTitleBlock" in st and tx:
                version = tx
            if not updated and tx.startswith("最后更新"):
                updated = tx
        if not version and title:
            m = re.search(r"[-－]\s*([0-9][0-9A-Za-z.\-]+)\s*$", title)
            if m:
                version = m.group(1)
        if title or body_html:
            cards.append({
                "title": title, "html": body_html,
                "image": images[0] if images else "", "fallback": fallback,
                "version": version, "updated": updated, "links": links,
            })
    commit = ""
    for x in root.iter():
        if _local(x.tag) == "MyIconTextButton" and "Commit" in str(x.attrib.get("ToolTip") or ""):
            commit = str(x.attrib.get("Text") or "").strip()
            if commit:
                break
    return {"welcome": welcome or "📰 欢迎使用新闻主页", "commit": commit,
            "cards": cards, "source": NEWS_URL}


def load_bundled():
    """首次打开立刻显示的内置新闻快照（离线也能看到内容）。"""
    try:
        parsed = parse_news_xaml(_BUNDLED.read_text("utf-8"))
        parsed["cached"] = True
        return parsed
    except Exception:
        return {"welcome": "📰 欢迎使用新闻主页", "commit": "", "cards": [],
                "source": NEWS_URL, "cached": True}


def fetch_news(timeout: int = 20):
    """联网读取最新 News.xaml；失败时回退到用户缓存 / 内置快照。"""
    errors = []
    try:
        req = urllib.request.Request(NEWS_URL, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(4 * 1024 * 1024)
        text = raw.decode("utf-8-sig", "replace")
        parsed = parse_news_xaml(text)
        if not parsed.get("cards"):
            raise ValueError("新闻内容为空")
        parsed["cached"] = False
        try:
            _CACHE.parent.mkdir(parents=True, exist_ok=True)
            _CACHE.write_text(text, "utf-8")
        except Exception:
            pass
        return parsed
    except Exception as e:  # noqa: BLE001
        errors.append(str(e))
    for p in (_CACHE, _BUNDLED):
        try:
            if p.is_file():
                parsed = parse_news_xaml(p.read_text("utf-8"))
                if parsed.get("cards"):
                    parsed["cached"] = True
                    return parsed
        except Exception as e:  # noqa: BLE001
            errors.append(str(e))
    raise RuntimeError(errors[0] if errors else "新闻加载失败")


def fetch_image(url: str, timeout: int = 20) -> bytes:
    """下载新闻图片，按 URL 缓存到数据目录。"""
    url = str(url or "").strip()
    if not url.startswith(("http://", "https://")):
        return b""
    key = hashlib.md5(url.encode("utf-8")).hexdigest() + ".img"
    path = _IMAGE_CACHE / key
    try:
        if path.is_file():
            data = path.read_bytes()
            if data:
                return data
    except Exception:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read(8 * 1024 * 1024)
        if data:
            try:
                _IMAGE_CACHE.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            except Exception:
                pass
        return data
    except Exception:
        return b""
