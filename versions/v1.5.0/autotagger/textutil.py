# -*- coding: utf-8 -*-
"""文本规范化、相似度、文件名解析、繁简转换等工具。"""
from __future__ import annotations

import difflib
import re
import unicodedata

try:
    import zhconv as _zhconv
except Exception:  # noqa: BLE001
    _zhconv = None


_BRACKET_RE = re.compile(r"[\(（\[【][^\)）\]】]*[\)）\]】]")
_VERSION_WORDS = (
    "伴奏", "纯音乐", "钢琴版", "吉他版", "翻唱", "烟嗓", "女声版", "男声版",
    "dj", "remix", "karaoke", "ktv", "instrumental", "off vocal", "offvocal",
    "铃声", "片段", "加速版", "减速版", "慢摇", "串烧", "混音", " concerts", "演唱会",
)
_CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


def has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text or ""))


def to_simplified(text: str) -> str:
    if _zhconv is None or not text:
        return text or ""
    try:
        return _zhconv.convert(text, "zh-cn")
    except Exception:  # noqa: BLE001
        return text


def to_traditional(text: str) -> str:
    if _zhconv is None or not text:
        return text or ""
    try:
        return _zhconv.convert(text, "zh-hant")
    except Exception:  # noqa: BLE001
        return text


def norm_text(text: str) -> str:
    """小写、全角转半角、繁转简、去掉空白和标点，用于相似度比较。"""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = to_simplified(text).lower()
    return "".join(ch for ch in text if ch.isalnum())


def core_title(title: str) -> str:
    """去掉括号里的版本说明（Live / 伴奏 / 电影主题曲…）。"""
    return _BRACKET_RE.sub("", title or "").strip()


def has_alt_version(title: str) -> bool:
    low = (title or "").lower()
    return any(word in low for word in _VERSION_WORDS)


def similarity(a: str, b: str) -> float:
    na, nb = norm_text(a), norm_text(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def artist_similarity(want: str, got: str) -> float:
    """支持「周杰伦」「周杰伦/费玉清」「Jay Chou & 某」这种多歌手写法。"""
    nw = norm_text(want)
    ng = norm_text(got)
    if not nw or not ng:
        return 0.0
    if nw == ng:
        return 1.0
    if nw in ng or ng in nw:
        return 0.95
    parts = re.split(r"[/、,，&;；×xX\+\s]+", got or "")
    best = 0.0
    for i in range(len(parts)):
        for j in range(i + 1, len(parts) + 1):
            seg = "".join(parts[i:j])
            if not seg:
                continue
            ns = norm_text(seg)
            if not ns:
                continue
            if ns == nw:
                return 1.0
            best = max(best, difflib.SequenceMatcher(None, nw, ns).ratio())
    best = max(best, difflib.SequenceMatcher(None, nw, ng).ratio())
    return best


def strip_quality_suffix(stem: str) -> str:
    """去掉 QQ 音乐等下载文件名末尾的 `_EM` / `_SQ` / `_H` 音质后缀。"""
    known = {"EM", "H", "L", "S", "SQ", "HQ", "F", "M", "1"}
    head, _, tail = stem.rpartition("_")
    if head and tail and len(tail) <= 3 and tail.upper() in known:
        return head
    return stem


_TRACK_PREFIX_RE = re.compile(r"^\s*\d{1,3}\s*[-.、_]\s*")
_SPLIT_DASH_RE = re.compile(r"\s+[-–—]\s+")


def parse_filename(stem: str) -> tuple[str, str]:
    """从文件名拆出 (歌名, 歌手)，兼容「歌名 - 歌手」与「歌手 - 歌名」两种写法。

    国内下载常见「歌名 - 歌手」，先按这个猜；另一种顺序由 filename_hypotheses 提供，
    搜索时会依次尝试，所以不依赖这里猜得对不对。
    """
    stem = strip_quality_suffix(stem)
    stem = _TRACK_PREFIX_RE.sub("", stem)
    parts = _SPLIT_DASH_RE.split(stem, maxsplit=1)
    if len(parts) == 2:
        left = " ".join(parts[0].replace("_", " ").split())
        right = " ".join(parts[1].replace("_", " ").split())
        if left and right:
            return left, right
    return " ".join(stem.replace("_", " ").split()), ""


def filename_hypotheses(stem: str) -> list[tuple[str, str]]:
    """返回文件名的所有可能拆法：[(歌名, 歌手), ...]，含两种顺序和纯歌名。"""
    out: list[tuple[str, str]] = []
    primary = parse_filename(stem)
    out.append(primary)
    clean = _TRACK_PREFIX_RE.sub("", strip_quality_suffix(stem))
    parts = _SPLIT_DASH_RE.split(clean, maxsplit=1)
    if len(parts) == 2:
        left = " ".join(parts[0].replace("_", " ").split())
        right = " ".join(parts[1].replace("_", " ").split())
        if left and right and (right, left) != primary:
            out.append((right, left))  # 另一种顺序：歌手 - 歌名
    for title, _artist in list(out):
        if (title, "") not in out:
            out.append((title, ""))
    return out


_CODE_ALIASES = {
    "utf-8": "UTF-8", "utf8": "UTF-8", "utf_8": "UTF-8",
    "utf-16": "UTF-16", "utf16": "UTF-16", "utf-16le": "UTF-16",
    "utf-8-sig": "UTF-8 BOM", "utf-8 bom": "UTF-8 BOM",
    "gbk": "GBK", "gb2312": "GB2312", "gb18030": "GB18030", "big5": "Big5",
    "latin-1": "Latin-1", "iso-8859-1": "Latin-1",
}


def codec_for(name: str):
    """把界面上的编码名映射成 Python codec。"""
    table = {
        "UTF-8": "utf-8", "UTF-8 BOM": "utf-8-sig", "UTF-16": "utf-16",
        "GBK": "gbk", "GB18030": "gb18030", "GB2312": "gb2312",
        "Big5": "big5", "Latin-1": "latin-1",
    }
    return table.get(name, "utf-8")


def human_size(num: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024.0
    return f"{num:.1f} GB"


def format_duration(seconds: float) -> str:
    if not seconds or seconds <= 0:
        return "--:--"
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def decode_bytes(data: bytes) -> str:
    """尽量把标签里的字节解码成字符串（ID3v1 老标签常见 GBK/Latin-1 混用）。"""
    if isinstance(data, str):
        return data
    for enc in ("utf-8", "utf-16", "gbk", "big5", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:  # noqa: BLE001
            continue
    return data.decode("utf-8", "replace")

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL", *{f"COM{i}" for i in range(1, 10)}, *{f"LPT{i}" for i in range(1, 10)}}


def safe_filename(text: str, fallback: str = "未命名", max_len: int = 160) -> str:
    """把歌名/歌手/专辑等转成 Windows 合法文件名片段。"""
    s = str(text or "").strip()
    s = _INVALID_FILENAME_CHARS.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if not s:
        s = fallback
    if s.upper() in _RESERVED_NAMES:
        s = "_" + s
    # Windows 单个文件名片段按 UTF-16 预留余量；超长截断
    while len(s.encode("utf-16-le")) > max_len * 2:
        s = s[:-1]
    return s or fallback


def format_track_filename(meta: dict, template: str, fallback_stem: str = "") -> str:
    """按模板生成文件名（不含扩展名）。支持 {title} {artist} {album} {year} {track} {disc} {genre}。"""
    meta = meta or {}
    title = str(meta.get("title") or "").strip()
    artist = str(meta.get("artist") or "").strip()
    album = str(meta.get("album") or "").strip()
    year = str(meta.get("year") or "").strip()
    track = str(meta.get("track") or "").strip()
    disc = str(meta.get("disc") or "").strip()
    genre = str(meta.get("genre") or "").strip()
    if track.isdigit():
        track = track.zfill(2)
    values = {
        "title": safe_filename(title, ""),
        "artist": safe_filename(artist, ""),
        "album": safe_filename(album, ""),
        "year": safe_filename(year, ""),
        "track": safe_filename(track, ""),
        "disc": safe_filename(disc, ""),
        "genre": safe_filename(genre, ""),
    }
    template = (template or "").strip()
    if not template:
        template = "{title} - {artist}"
    try:
        out = template.format(**values)
    except Exception:
        # 模板写错时退回安全写法
        out = f"{values.get('title', '')} - {values.get('artist', '')}".strip(" -")
    # 清理模板里留下的空项、连续分隔符
    out = re.sub(r"\s*-\s*-\s*", " - ", out or "")
    out = re.sub(r"^\s*-\s*|\s*-\s*$", "", out)
    out = re.sub(r"\s+", " ", out).strip(" .")
    if not out:
        out = safe_filename(fallback_stem, "未命名")
    return safe_filename(out, "未命名")


def normalize_artist_separator(text: str, sep: str = " / ") -> str:
    """按设置统一多艺术家连接符。"""
    if not text:
        return ""
    sep = sep or " / "
    parts = [p.strip() for p in re.split(r"\s*(?:/|／|、|;|；|&|＆)\s*", str(text)) if p.strip()]
    return sep.join(parts) if parts else ""
