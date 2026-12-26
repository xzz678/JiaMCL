"""Modrinth 模组检索与下载。"""
import functools
import json
import math
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

from . import net

MODRINTH = "https://api.modrinth.com/v2"
UA = "SakuraLauncher/1.0 (+https://modrinth.com) MinecraftLauncher"


def _req(url: str, timeout: int = 25):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return resp.read()


def _get_json(url: str, timeout: int = 25):
    return json.loads(_req(url, timeout).decode("utf-8"))


# ---------------------------------------------------------------------------
# 中文译名搜索
#
# 数据来自 PCL-Living-Fork 的 Resource\WikiEntries.txt：
# 每行是「Modrinth/CurseForge slug | 中文名」，最后一行是 base86 编码的热度。
# 这里只取与 Modrinth 搜索相关的字段，不联网也能把「钠」「机械动力」翻译成
# 对应的英文检索词，效果与 PCL 的中文名搜索一致。
# ---------------------------------------------------------------------------
_WIKI_FILE = "pcl_wiki_entries.txt"
_WIKI_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz/+=!?@#$%^&*()[]{}<>;:',"
_WIKI_CACHE = None
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def _asset_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if not base:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets", name)


@functools.lru_cache(maxsize=256)
def _simplify_chinese(value: str) -> str:
    """繁体转简体（Windows API）；失败时退回 NFKC，至少保证宽度统一。"""
    if not value:
        return value
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            k = ctypes.WinDLL("kernel32", use_last_error=True)
            fn = k.LCMapStringEx
            fn.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPCWSTR,
                           ctypes.c_int, wintypes.LPWSTR, ctypes.c_int,
                           ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
            fn.restype = ctypes.c_int
            n = fn("zh-CN", 0x02000000, value, len(value), None, 0,
                   None, None, None)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                got = fn("zh-CN", 0x02000000, value, len(value), buf, n + 1,
                         None, None, None)
                if got:
                    return buf.value[:got]
        except Exception:
            pass
    try:
        return unicodedata.normalize("NFKC", value)
    except Exception:
        return value


def _has_cjk(value: str) -> bool:
    return bool(_CJK_RE.search(value or ""))


def _english_name(text: str) -> str:
    """从「中文名 (English Name)」中取出括号里的英文名。"""
    text = (text or "").strip()
    if not text.endswith(")"):
        return ""
    depth = 0
    for i in range(len(text) - 1, -1, -1):
        ch = text[i]
        if ch == ")":
            depth += 1
        elif ch == "(":
            depth -= 1
            if depth == 0:
                if i <= 0 or text[i - 1] != " ":
                    return ""
                return text[i + 1:-1]
    return ""


def _humanize_slug(slug: str) -> str:
    slug = (slug or "").replace("-", " ").replace("_", " ").strip()
    return slug.capitalize() if slug else ""


def _b86_to_int(text: str) -> int:
    n = 0
    for ch in text:
        n = n * 86 + _WIKI_ALPHABET.index(ch)
    return n


def _load_wiki_entries() -> list:
    """解析 PCL 的 WikiEntries 索引（首次调用时读取，之后走内存缓存）。"""
    global _WIKI_CACHE
    if _WIKI_CACHE is not None:
        return _WIKI_CACHE
    try:
        text = Path(_asset_path(_WIKI_FILE)).read_text("utf-8")
    except Exception:
        _WIKI_CACHE = []
        return _WIKI_CACHE
    lines = text.splitlines()
    if len(lines) < 2:
        _WIKI_CACHE = []
        return _WIKI_CACHE
    try:
        groups = [_b86_to_int(lines[-1][i:i + 3])
                  for i in range(0, len(lines[-1]), 3)]
    except Exception:
        groups = []
    entries = []
    gi = 0
    for line in lines[:-1]:
        if not line.strip():
            continue
        popularity = groups[gi] if gi < len(groups) else 0
        gi += 1
        for item in line.split("\u00a8"):
            if not item.strip():
                continue
            parts = item.split("|")
            slug_text = parts[0]
            chinese = (parts[-1] if len(parts) >= 2 else "").strip()
            if not chinese:
                continue
            cf_slug = mod_slug = ""
            if slug_text.startswith("@"):
                mod_slug = slug_text[1:]
            elif slug_text.endswith("@"):
                cf_slug = slug_text[:-1]
                mod_slug = cf_slug
            elif "@" in slug_text:
                cf_slug, mod_slug = slug_text.split("@", 1)
            else:
                cf_slug = slug_text
            star_slug = cf_slug or mod_slug
            if "*" in chinese:
                chinese = chinese.replace(
                    "*", " (" + _humanize_slug(star_slug) + ")")
            english = _english_name(chinese)
            # 与 PCL 一样：没有 Modrinth slug 也没有英文名时，无法生成有效的
            # Modrinth 检索词，跳过这一条。
            if not (english or mod_slug):
                continue
            short = chinese.split(" (", 1)[0].strip()
            aliases = [x.strip().lower() for x in short.split("/") if x.strip()]
            if not aliases:
                continue
            en_alias = ((english or "") + " " + (mod_slug or "")).strip().lower()
            entries.append({
                "chinese": chinese,
                "chinese_short": short,
                "english": english,
                "slug": mod_slug,
                "cf_slug": cf_slug,
                "popularity": popularity,
                "zh_aliases": aliases,
                "en_alias": en_alias,
            })
    _WIKI_CACHE = entries
    return entries


_WIKI_NAME_INDEX = None


def _wiki_fold_name(value: str) -> str:
    """对齐 PCL 的英文名比较：忽略大小写、标点、加载器尾缀与品牌前缀。"""
    import unicodedata
    s = unicodedata.normalize("NFKC", str(value or "")).lower()
    s = re.sub(r"\s*[\[(]\s*(?:forge|fabric|quilt|neoforge|liteloader)"
               r"(?:\s*[/+,&]\s*(?:forge|fabric|quilt|neoforge|liteloader))*"
               r"\s*[\])]\s*$", "", s)
    s = re.sub(r"^\s*\[[a-z0-9]{2,12}\]\s*", "", s)
    # 平台名与百科名可能带有 "~"、"|"、":" 分隔的品牌前缀；取尾部核心名称
    parts = re.split(r"\s+(?:~+|\||:)\s+", s)
    if len(parts) > 1:
        s = parts[-1]
    return re.sub(r"[^0-9a-z]+", "", s)


def _wiki_name_compatible(entry: dict, raw_name: str) -> bool:
    expected = str(entry.get("english") or "")
    if not expected:
        return True
    if not raw_name:
        return False
    return _wiki_fold_name(expected) == _wiki_fold_name(raw_name)


def _wiki_name_lookup():
    """建立 PCL WikiEntries 的 Modrinth slug / 英文名索引（懒加载）。"""
    global _WIKI_NAME_INDEX
    if _WIKI_NAME_INDEX is not None:
        return _WIKI_NAME_INDEX
    by_slug, by_name = {}, {}
    for entry in _load_wiki_entries():
        slug = str(entry.get("slug") or "").strip().lower()
        if slug:
            by_slug.setdefault(slug, []).append(entry)
        name = _wiki_fold_name(entry.get("english") or "")
        if name:
            by_name.setdefault(name, []).append(entry)
    _WIKI_NAME_INDEX = (by_slug, by_name)
    return _WIKI_NAME_INDEX


def wiki_display_name(hit: dict) -> str:
    """返回 PCL 百科里的中文短名；没有可靠匹配或中文与原文相同则返回空。"""
    if not hit:
        return ""
    title = str(hit.get("title") or "").strip()
    slug = str(hit.get("slug") or "").strip().lower()
    if not title:
        return ""
    by_slug, by_name = _wiki_name_lookup()
    match = None
    for entry in by_slug.get(slug, []):
        if _wiki_name_compatible(entry, title):
            match = entry
            break
    if match is None:
        # 对齐 PCL 的英文名匹配：部分平台 slug 与百科旧 slug 不同（如
        # FerriteCore 在表里是 ferrite-core，但按英文名仍能唯一命中）。
        candidates = [e for e in by_name.get(_wiki_fold_name(title), [])
                      if _wiki_name_compatible(e, title)]
        if candidates:
            match = max(candidates, key=lambda e: int(e.get("popularity") or 0))
    if match is None:
        return ""
    cn = str(match.get("chinese_short") or "").strip()
    if not cn or _wiki_fold_name(cn) == _wiki_fold_name(title):
        return ""
    return cn


def attach_wiki_display(hit: dict) -> dict:
    """给搜索结果补上 PCL 风格的双语标题（中文名 | 英文原名）。"""
    if not isinstance(hit, dict):
        return hit
    try:
        cn = wiki_display_name(hit)
    except Exception:
        cn = ""
    title = str(hit.get("title") or "")
    if cn:
        hit["cn_name"] = cn
        hit["display_title"] = f"{cn} | {title}"
    else:
        hit["cn_name"] = ""
        hit["display_title"] = title
    return hit


def _similarity(source: str, query: str) -> float:
    """PCL ResourceSearchMatching.Similarity 的 Python 版本。"""
    if not source or not query:
        return 0.0
    sb = list(source.lower().replace(" ", ""))
    q = query.lower().replace(" ", "")
    if not q:
        return 0.0
    source_len = len(sb)
    total = 0.0
    i = 0
    qlen = len(q)
    while i < qlen:
        best_len = 0
        best_j = 0
        j = 0
        while j < len(sb):
            k = 0
            while i + k < qlen and j + k < len(sb) and sb[j + k] == q[i + k]:
                k += 1
            if k > best_len:
                best_len = k
                best_j = j
            j += 1 if k <= 0 else k
        if best_len > 0:
            del sb[best_j:best_j + best_len]
            total += (1.4 ** (3 + best_len) - 3.6) * (
                1.0 + 0.3 * max(0, 3 - abs(i - best_j)))
        i += 1 if best_len <= 0 else best_len
    factor = 1.0 if qlen > 2 else (3 - qlen)
    return total / qlen * (3.0 / math.sqrt(source_len + 15.0)) * factor


@functools.lru_cache(maxsize=128)
def resolve_chinese_query(query: str):
    """把中文名转成 Modrinth 检索词；匹配不到返回 None。"""
    original = (query or "").strip()
    if not original or not _has_cjk(original):
        return None
    q = _simplify_chinese(original).lower()
    parts = [p for p in q.split() if p]
    entries = _load_wiki_entries()
    if not parts or not entries:
        return None

    def score_entry(entry, need_absolute=True):
        zh_aliases = entry["zh_aliases"]
        en_aliases = [entry["en_alias"]] if entry["en_alias"] else []
        all_aliases = zh_aliases + en_aliases
        absolute = bool(parts) and all(
            any(p in alias.replace(" ", "") for alias in all_aliases)
            for p in parts)
        if need_absolute and not absolute:
            return None
        sim_total = 0.0
        weight_total = 0.0
        if zh_aliases:
            sim_total += max(_similarity(a, q) for a in zh_aliases)
            weight_total += 1.0
        if en_aliases:
            sim_total += max(_similarity(a, q) for a in en_aliases) * 0.5
            weight_total += 0.5
        sim = sim_total / weight_total if weight_total else 0.0
        if not absolute and sim < 0.35:
            return None
        return absolute, sim

    candidates = []
    for entry in entries:
        score = score_entry(entry, need_absolute=True)
        if score is not None:
            candidates.append((score[0], score[1], entry["popularity"], entry))
    if not candidates:
        for entry in entries:
            score = score_entry(entry, need_absolute=False)
            if score is not None:
                candidates.append((score[0], score[1], entry["popularity"], entry))
    if not candidates:
        return None
    # PCL 的选词打分是 similarity × popularity；这里用同一思路在候选词条间
    # 选取检索词，避免「物品管理器」被热度较低的冷门同名模组抢走。
    candidates.sort(key=lambda t: (t[0], t[1] * max(t[2], 1)), reverse=True)
    _, sim, _pop, best = candidates[0]
    slug = best["slug"] or ""
    alt = best["english"] or _humanize_slug(slug or best["cf_slug"])
    if not alt:
        return None
    return {
        "query": alt,
        "slug": slug,
        "slug_query": _humanize_slug(slug),
        "chinese": best["chinese"],
        "chinese_short": best["chinese_short"],
        "english": best["english"],
        "popularity": best["popularity"],
        "similarity": round(float(sim), 4),
    }


def _modrinth_search(query: str, mc_version: str, loader: str, limit: int,
                     offset: int, sort: str, project_type: str,
                     category: str) -> dict:
    pt = project_type or "mod"
    facets = [[f"project_type:{pt}"]]
    if mc_version:
        facets.append([f"versions:{mc_version}"])
    if loader and pt == "mod":
        facets.append([f"categories:{loader}"])
    if category:
        facets.append([f"categories:{category}"])
    params = {
        "query": query or "",
        "limit": str(limit),
        "offset": str(offset),
        "index": sort,
        "facets": json.dumps(facets, ensure_ascii=False),
    }
    url = f"{MODRINTH}/search?" + urllib.parse.urlencode(params)
    data = _get_json(url)
    hits = []
    for h in data.get("hits", []):
        hits.append({
            "id": h.get("project_id"),
            "slug": h.get("slug"),
            "title": h.get("title"),
            "description": h.get("description"),
            "icon": h.get("icon_url"),
            "downloads": h.get("downloads", 0),
            "author": h.get("author"),
            "categories": h.get("categories", []),
            "versions": h.get("versions", []),
            "updated": h.get("date_modified") or h.get("date_created") or "",
            "source": "Modrinth",
        })
    return {"hits": hits, "total": data.get("total_hits", len(hits))}


def _direct_project_hit(slug: str, project_type: str, mc_version: str,
                        loader: str):
    """按 Modrinth slug 取一个项目，排到中文名搜索结果最前面。

    这正是 PCL 的 WikiEntry 直链逻辑：中文名命中后不只拿英文关键词搜，
    还会直接按译名表里的 Modrinth slug 取项目。
    """
    slug = (slug or "").strip()
    if not slug:
        return None
    try:
        url = f"{MODRINTH}/project/{urllib.parse.quote(slug, safe='')}"
        d = _get_json(url)
    except Exception:
        return None
    if project_type and (d.get("project_type") or project_type) != project_type:
        return None
    if mc_version and mc_version not in (d.get("game_versions") or []):
        return None
    if project_type == "mod" and loader and loader not in (d.get("loaders") or []):
        return None
    return {
        "id": d.get("id"),
        "slug": d.get("slug"),
        "title": d.get("title"),
        "description": d.get("description"),
        "icon": d.get("icon_url"),
        "downloads": d.get("downloads", 0),
        "author": "",
        "categories": d.get("categories", []),
        "versions": (d.get("game_versions") or [])[:4],
        "updated": d.get("updated") or d.get("published") or "",
        "source": "Modrinth",
    }


def search(query: str, mc_version: str = "", loader: str = "", limit: int = 18,
           offset: int = 0, sort: str = "relevance", project_type: str = "mod",
           category: str = "") -> dict:
    pt = project_type or "mod"
    original = (query or "").strip()
    used = original
    wiki = None
    if pt in ("mod", "datapack") and _has_cjk(original):
        try:
            wiki = resolve_chinese_query(original)
        except Exception:
            wiki = None
        if wiki and wiki.get("query"):
            used = wiki["query"]
    try:
        data = _modrinth_search(used, mc_version, loader, limit, offset, sort,
                                pt, category)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"模组搜索失败：{e}")
    if wiki and not data.get("hits") and used != original:
        # 英文名没搜到就试一下 slug，再不行再回退到用户原文。
        for fallback_query in (wiki.get("slug_query"), original):
            if not fallback_query or fallback_query == used:
                continue
            try:
                fb = _modrinth_search(fallback_query, mc_version, loader, limit,
                                      offset, sort, pt, category)
            except Exception:
                fb = None
            if fb and fb.get("hits"):
                data = fb
                used = fallback_query
                data["wiki_fallback"] = True
                break
    data["query_original"] = original
    data["query_used"] = used
    if wiki:
        data["wiki"] = wiki
        direct = _direct_project_hit(wiki.get("slug"), pt, mc_version, loader)
        if direct:
            hits = list(data.get("hits") or [])
            direct_id = direct.get("id")
            direct_slug = direct.get("slug")
            rest = []
            for h in hits:
                if h.get("id") == direct_id or h.get("slug") == direct_slug:
                    if not direct.get("author"):
                        direct["author"] = h.get("author") or ""
                    if not direct.get("icon"):
                        direct["icon"] = h.get("icon")
                    continue
                rest.append(h)
            if not direct.get("author"):
                direct["author"] = "Modrinth"
            data["hits"] = [direct] + rest
            data["total"] = max(int(data.get("total") or 0), len(data["hits"]))
            data["wiki_direct"] = True
    for _hit in data.get("hits") or []:
        attach_wiki_display(_hit)
    return data



def project_versions(project_id: str, mc_version: str = "", loader: str = "") -> list:
    params = {}
    if mc_version:
        params["game_versions"] = json.dumps([mc_version])
    if loader:
        params["loaders"] = json.dumps([loader])
    url = f"{MODRINTH}/project/{project_id}/version"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        return _get_json(url)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取模组版本失败：{e}")


def pick_file(version: dict) -> dict:
    files = version.get("files") or []
    for f in files:
        if f.get("primary"):
            return f
    return files[0] if files else None


def install_mod(project_id: str, mc_version: str = "", loader: str = "",
                mods_dir=None, on_log=None, project_type: str = "mod",
                instance_dir=None, on_progress=None) -> Path:
    """下载并安装到实例对应目录（mods / resourcepacks / shaderpacks / datapacks）。"""
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda *_a: None)
    prog(0.01, "获取版本列表")
    versions = project_versions(project_id, mc_version, loader)
    if not versions:
        raise RuntimeError("没有匹配当前游戏版本的文件，换个版本或加载器再试")
    versions.sort(key=lambda v: v.get("date_published") or "", reverse=True)
    version = versions[0]
    f = pick_file(version)
    if not f:
        raise RuntimeError("该版本没有可下载文件")
    sub = {"mod": "mods", "resourcepack": "resourcepacks",
           "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
    if mods_dir:
        mods_dir = Path(mods_dir)
    else:
        base = None
        try:
            from . import instances
            inst = instances.current()
            if inst:
                base = instances.instance_dir(inst)
        except Exception:
            base = None
        if base is None:
            from .config import cfg
            base = Path(cfg.game_dir)
        mods_dir = Path(base) / sub
    mods_dir.mkdir(parents=True, exist_ok=True)
    dest = mods_dir / f.get("filename", "mod.jar")
    log(f"下载 {dest.name}（{net.human_size(f.get('size'))}）…")
    net.download_file_progress(f["url"], dest, f.get("size"), use_mirror=False,
                               on_progress=prog, label=f"下载 {dest.name}")
    log(f"已安装到 {dest}")
    return dest


def fetch_icon(url: str, timeout: int = 15) -> bytes:
    if not url:
        return b""
    try:
        r = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.read(2 * 1024 * 1024)
    except Exception:
        return b""

def project(project_id: str) -> dict:
    """获取项目详情（简介 body、图集、下载量、分类、链接）。"""
    try:
        d = _get_json(f"{MODRINTH}/project/{project_id}")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取详情失败：{e}")
    return attach_wiki_display({
        "id": d.get("id"),
        "slug": d.get("slug"),
        "title": d.get("title"),
        "description": d.get("description"),
        "body": d.get("body") or "",
        "icon": d.get("icon_url"),
        "downloads": d.get("downloads", 0),
        "followers": d.get("followers", 0),
        "author": (d.get("team") or project_id),
        "categories": d.get("categories", []),
        "loaders": d.get("loaders", []),
        "game_versions": d.get("game_versions", []),
        "gallery": [g.get("url") for g in (d.get("gallery") or []) if g.get("url")],
        "license": (d.get("license") or {}).get("name"),
        "source_url": d.get("source_url"),
        "issues_url": d.get("issues_url"),
    })


def all_versions(project_id: str, mc_version: str = "", loader: str = "") -> list:
    """列出所有版本（含游戏版本、加载器、发布时间），用于详情页选版本。"""
    try:
        raw = _get_json(f"{MODRINTH}/project/{project_id}/version")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"获取版本列表失败：{e}")
    out = []
    for v in raw:
        gvs = v.get("game_versions") or []
        lds = v.get("loaders") or []
        if mc_version and mc_version not in gvs:
            continue
        if loader and loader not in lds:
            continue
        f = pick_file(v)
        out.append({
            "id": v.get("id"),
            "name": v.get("name") or v.get("version_number"),
            "version_number": v.get("version_number"),
            "game_versions": gvs,
            "loaders": lds,
            "date": (v.get("date_published") or "")[:10],
            "channel": v.get("version_type") or "release",
            "downloads": v.get("downloads", 0),
            "filename": (f or {}).get("filename"),
            "size": (f or {}).get("size"),
            "url": (f or {}).get("url"),
            "raw": v,
        })
    out.sort(key=lambda x: x["date"], reverse=True)
    return out


def target_dir(project_type: str = "mod", mods_dir=None) -> Path:
    sub = {"mod": "mods", "resourcepack": "resourcepacks",
           "shader": "shaderpacks", "datapack": "datapacks"}.get(project_type, "mods")
    if mods_dir:
        return Path(mods_dir)
    base = None
    try:
        from . import instances
        inst = instances.current()
        if inst:
            base = instances.instance_dir(inst)
    except Exception:
        base = None
    if base is None:
        from .config import cfg
        base = Path(cfg.game_dir)
    return Path(base) / sub


def install_version_obj(version: dict, project_type: str = "mod",
                        mods_dir=None, on_log=None, on_progress=None) -> Path:
    """按版本字典（all_versions 的 raw）下载安装指定版本。"""
    log = on_log or (lambda *_: None)
    prog = on_progress or (lambda *_a: None)
    v = version.get("raw") if "raw" in version else version
    f = pick_file(v)
    if not f:
        raise RuntimeError("该版本没有可下载文件")
    d = target_dir(project_type, mods_dir)
    d.mkdir(parents=True, exist_ok=True)
    dest = d / f.get("filename", "download.jar")
    log(f"下载 {dest.name}（{net.human_size(f.get('size'))}）…")
    net.download_file_progress(f["url"], dest, f.get("size"), use_mirror=False,
                               on_progress=prog, label=f"下载 {dest.name}")
    log(f"已安装到 {dest}")
    return dest
