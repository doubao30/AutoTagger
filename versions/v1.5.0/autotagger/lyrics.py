# -*- coding: utf-8 -*-
"""LRC 歌词处理：解析、繁简转换、英文→中文翻译、双语文案排版、编码保存。"""
from __future__ import annotations

import re
import time
import urllib.parse
import urllib.request

from .models import Settings
from .textutil import has_cjk, to_simplified, to_traditional, codec_for

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

_TS_RE = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_META_RE = re.compile(r"^\[(ti|ar|al|by|offset|re|ve|length|kana|hash|sign|qq|total|tool|encoding|id):(.*)\]\s*$", re.I)
_SMALL_TAG = "{\\fs14}"

_translate_cache: dict[tuple[str, str], str] = {}

SAMPLE_LRC = """[ti:Sample Song]
[ar:Demo Singer]
[00:00.00]Sample Song - Demo Singer
[00:12.50]I love you more than words can say
[00:18.20]中文原句在这里不需要翻译
[00:24.00]Every night I dream of you
[00:30.00]We will never say goodbye"""


SAMPLE_TRANS_LRC = """[00:00.00]示例歌曲 - 演示歌手
[00:12.50]我爱你，胜过千言万语
[00:24.00]每个夜晚我都梦见你
[00:30.00]我们永远不会说再见"""


# ================================================================ 解析 / 工具

def parse_lrc(text: str) -> tuple[list[tuple[str, str]], list[tuple[int, str, str]]]:
    """返回 (元数据头列表[(key,value)], 歌词行[(时间毫秒, 原始时间标签, 文本)])。

    同一行有多个时间标签时会展开成多行。纯文本行时间为 -1。
    """
    headers: list[tuple[str, str]] = []
    lines: list[tuple[int, str, str]] = []
    for raw in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        stripped = raw.strip()
        if not stripped:
            continue
        meta = _META_RE.match(stripped)
        if meta:
            headers.append((meta.group(1).lower(), meta.group(2).strip()))
            continue
        tags = list(_TS_RE.finditer(stripped))
        if not tags:
            lines.append((-1, "", stripped))
            continue
        content = stripped[tags[-1].end():].strip()
        for m in tags:
            minutes = int(m.group(1))
            seconds = int(m.group(2))
            frac = m.group(3) or ""
            if len(frac) == 1:
                ms = int(frac) * 100
            elif len(frac) == 2:
                ms = int(frac) * 10
            elif len(frac) == 3:
                ms = int(frac)
            else:
                ms = 0
            ts = (minutes * 60 + seconds) * 1000 + ms
            lines.append((ts, m.group(0), content))
    lines.sort(key=lambda x: (x[0] < 0, x[0]))
    return headers, lines


def format_ts(ms: int, style: str = "xx") -> str:
    ms = max(0, int(ms))
    minutes = ms // 60000
    seconds = (ms % 60000) // 1000
    milli = ms % 1000
    if style == "xxx":
        return f"[{minutes:02d}:{seconds:02d}.{milli:03d}]"
    return f"[{minutes:02d}:{seconds:02d}.{milli // 10:02d}]"


def is_english_line(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]", text or "")) and not has_cjk(text)


# ================================================================ 翻译

def _http_post(url: str, data: bytes, timeout: float = 12) -> bytes:
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _google_translate(text: str, timeout: float = 12) -> str:
    """Google 免费 gtx 接口（整段多行）。"""
    params = urllib.parse.urlencode({
        "client": "gtx", "sl": "auto", "tl": "zh-CN", "dt": "t", "q": text,
    }).encode("utf-8")
    raw = _http_post("https://translate.googleapis.com/translate_a/single?" + params.decode("ascii"),
                     data=b"", timeout=timeout)
    import json
    payload = json.loads(raw.decode("utf-8", "replace"))
    parts = []
    for seg in payload[0]:
        if seg and seg[0]:
            parts.append(seg[0])
    return "".join(parts)


def _mymemory_translate(text: str, timeout: float = 12) -> str:
    url = "https://api.mymemory.translated.net/get?" + urllib.parse.urlencode({
        "q": text, "langpair": "en|zh-CN",
    })
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        import json
        payload = json.loads(resp.read().decode("utf-8", "replace"))
    translated = ((payload.get("responseData") or {}).get("translatedText")) or ""
    # MyMemory 偶尔会把配额提示塞进译文里
    if isinstance(translated, str) and "MYMEMORY WARNING" in translated.upper():
        return ""
    return translated.strip()


def _translate_lines_mymemory(lines: list[str], log=None) -> list[str]:
    """按 450 字符一组批量翻译；返回与输入等长的译文列表（失败为空串）。"""
    out: list[str] = [""] * len(lines)
    pending = [(i, ln) for i, ln in enumerate(lines)
               if ln and (lines[i].strip(), "mymemory") not in _translate_cache]
    for i, ln in enumerate(lines):
        if ln and (ln.strip(), "mymemory") in _translate_cache:
            out[i] = _translate_cache[(ln.strip(), "mymemory")]

    chunks: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    current_len = 0
    for item in pending:
        length = len(item[1]) + 1
        if current and current_len + length > 450:
            chunks.append(current)
            current, current_len = [], 0
        current.append(item)
        current_len += length
    if current:
        chunks.append(current)

    for chunk in chunks:
        joined = "\n".join(text for _, text in chunk)
        translated = ""
        try:
            translated = _mymemory_translate(joined)
        except Exception as exc:  # noqa: BLE001
            if log:
                log(f"  · 翻译请求失败: {type(exc).__name__}: {exc}")
        parts = [p.strip() for p in translated.split("\n")] if translated else []
        if len(parts) == len(chunk) and all(parts):
            for (idx, src), dst in zip(chunk, parts):
                out[idx] = dst
                _translate_cache[(src.strip(), "mymemory")] = dst
        else:
            for idx, src in chunk:
                try:
                    dst = _mymemory_translate(src)
                except Exception:  # noqa: BLE001
                    dst = ""
                out[idx] = dst
                if dst:
                    _translate_cache[(src.strip(), "mymemory")] = dst
                time.sleep(0.15)
    return out


def translate_english_lines(lines: list[str], provider: str, log=None) -> dict[str, str]:
    """把英文行翻译成中文，返回 {原行: 译文}。provider: mymemory / google。"""
    result: dict[str, str] = {}
    todo = [ln for ln in dict.fromkeys(lines) if ln and is_english_line(ln)]
    if not todo:
        return result

    if provider == "google":
        # Google 整段批量翻，失败自动回退 MyMemory
        try:
            joined = "\n".join(todo)
            translated = _google_translate(joined)
            parts = [p.strip() for p in translated.split("\n")] if translated else []
            if len(parts) == len(todo) and all(parts):
                for src, dst in zip(todo, parts):
                    result[src] = dst
                    _translate_cache[(src.strip(), "google")] = dst
                return result
        except Exception as exc:  # noqa: BLE001
            if log:
                log(f"  · Google 翻译不可用，回退 MyMemory: {type(exc).__name__}")

    translated_list = _translate_lines_mymemory(todo, log)
    for src, dst in zip(todo, translated_list):
        if dst:
            result[src] = dst
    return result


# ================================================================ 渲染

def _header_block(headers: list[tuple[str, str]], convert: str) -> list[str]:
    out = []
    for key, value in headers:
        if convert == "t2s":
            value = to_simplified(value)
        elif convert == "s2t":
            value = to_traditional(value)
        out.append(f"[{key}:{value}]")
    return out


def _supplied_translation_map(original_lines: list[tuple[int, str, str]],
                              translation: str) -> dict[int, str]:
    """把平台自带的译文（LRC）按时间轴对齐到原文行，返回 {原文行索引: 译文}。"""
    if not translation or not translation.strip():
        return {}
    _, trans_lines = parse_lrc(translation)
    timed_trans = [(ts, text.strip()) for ts, _raw, text in trans_lines
                   if ts >= 0 and text and text.strip()]
    if not timed_trans:
        return {}
    result: dict[int, str] = {}
    used: set[int] = set()
    for idx, (ts, _raw, text) in enumerate(original_lines):
        if ts < 0 or not text:
            continue
        if not is_english_line(text) and not has_cjk(text):
            continue
        best_j, best_diff = -1, 10**9
        for j, (tts, ttext) in enumerate(timed_trans):
            if j in used:
                continue
            diff = abs(tts - ts)
            if diff < best_diff:
                best_diff, best_j = diff, j
        if best_j >= 0 and best_diff <= 1200:
            used.add(best_j)
            result[idx] = timed_trans[best_j][1]
    # 时间轴全部对不上（个别平台译文时间偏移较大）时，按顺序逐行对齐
    if not result:
        orig_timed = [(i, text) for i, (ts, _r, text) in enumerate(original_lines) if ts >= 0 and text]
        if len(orig_timed) == len(timed_trans):
            for (i, _text), (_ts, ttext) in zip(orig_timed, timed_trans):
                if ttext:
                    result[i] = ttext
    return result


def _split_zh_en(content: str, trans: str) -> tuple[str, str]:
    """返回 (中文, 英文)。原文英文+译文中文时是 (译文, 原文)，反之亦然。"""
    content_en = is_english_line(content)
    trans_en = is_english_line(trans)
    content_zh = has_cjk(content)
    trans_zh = has_cjk(trans)
    if content_en and (trans_zh or not trans_en):
        return trans, content
    if content_zh and trans_en:
        return content, trans
    if content_en:
        return trans, content
    # 原文中文，译文不是英文（例如中文同义改写）时，按中英可识别程度分配
    if trans_zh <= content_zh and trans_en:
        return content, trans
    return trans, content


def strip_small_tag(text: str) -> str:
    return (text or "").replace(_SMALL_TAG, "")


def _bilingual_pair(texts: list[str]) -> tuple[str, str] | None:
    """从同一时间戳的若干行里找出 (中文, 英文)；找不到中英配对各一行时返回 None。"""
    cleaned: list[str] = []
    for text in texts:
        text = strip_small_tag(text).strip()
        if text and text not in cleaned:
            cleaned.append(text)
    if len(cleaned) < 2:
        return None
    en = next((t for t in cleaned if is_english_line(t)), "")
    zh = next((t for t in cleaned if has_cjk(t)), "")
    if not en or not zh:
        return None
    return zh, en


def has_duplicate_timestamps(lrc_text: str) -> bool:
    """是否包含同一时间戳多行（旧版双行双语格式）。"""
    _headers, lines = parse_lrc(lrc_text or "")
    seen: set[int] = set()
    for ts, _raw, text in lines:
        if ts < 0 or not (text or "").strip():
            continue
        if ts in seen:
            return True
        seen.add(ts)
    return False


def repair_legacy_bilingual(text: str, settings: Settings, log=None) -> str:
    """把旧版「同时间戳双行」双语歌词修复为当前布局（默认单行兼容）。

    v1.2.0 及以前把英文、中文写成同一时间戳的两行；mpv.net / Windows Media Player 等播放器
    一个时间戳只保留最后一行，结果只剩中文。升级后即使不重新联网抓取，也能离线把已有
    .lrc 合并成当前布局，保证英文原版和中文都能显示。没有双行配对时原样返回。
    """
    if not text:
        return text
    layout = settings.lyric_layout
    if layout not in ("en_left", "zh_left", "en_top", "zh_top"):
        return text
    headers, lines = parse_lrc(text)
    if not lines:
        return text

    convert = settings.lyric_zh_convert
    if convert == "t2s":
        lines = [(ts, raw_tag, to_simplified(t)) for ts, raw_tag, t in lines]
    elif convert == "s2t":
        lines = [(ts, raw_tag, to_traditional(t)) for ts, raw_tag, t in lines]

    time_style = "xxx" if settings.lyric_normalize_time == "xxx" else "xx"
    small = _SMALL_TAG if settings.lyric_small_font else ""
    sep = settings.lyric_sep or " ｜ "

    out: list[str] = []
    if settings.lyric_keep_headers and not settings.lyric_strip_metadata and headers:
        out.extend(_header_block(headers, convert))

    changed = False
    i = 0
    while i < len(lines):
        ts, raw_tag, content = lines[i]
        if ts < 0:
            out.append(content)
            i += 1
            continue
        group = [(ts, raw_tag, content)]
        j = i + 1
        while j < len(lines) and lines[j][0] == ts:
            group.append(lines[j])
            j += 1
        pair = _bilingual_pair([g[2] for g in group]) if len(group) > 1 else None
        if pair:
            zh, en = pair
            first_raw_tag = group[0][1]
            tag = (first_raw_tag if settings.lyric_normalize_time == "keep" and first_raw_tag
                   else format_ts(ts, time_style))
            if layout == "en_left":
                out.append(f"{tag}{en}{sep}{zh}")
            elif layout == "zh_left":
                out.append(f"{tag}{zh}{sep}{en}")
            elif layout == "en_top":
                out.append(f"{tag}{en}")
                out.append(f"{tag}{small}{zh}")
            elif layout == "zh_top":
                out.append(f"{tag}{zh}")
                out.append(f"{tag}{small}{en}")
            changed = True
        else:
            for g_ts, g_raw, g_text in group:
                tag = (g_raw if settings.lyric_normalize_time == "keep" and g_raw
                       else format_ts(g_ts, time_style))
                if g_text:
                    out.append(f"{tag}{g_text}")
                else:
                    out.append(tag)
        i = j

    if not changed:
        return text
    if settings.lyric_remove_blank:
        out = [ln for ln in out if ln.strip()]
    repaired = "\n".join(out).strip()
    if log:
        log("  · 旧版同时间戳双行歌词已转换为当前布局")
    return repaired


def render_lyric(original: str, settings: Settings, translation: str = "", log=None) -> str:
    """按设置的 繁简转换 / 平台自带译文或可选机器翻译 / 双语排版 / 时间格式 输出最终 LRC 文本。

    translation：平台原版歌词自带的官方译文（QQ 的 trans / 网易云的 tlyric）。
    默认 lyric_translate=off，不做机器翻译；只要平台原版带译文，就按布局与原文合并。
    默认 en_left 为单行兼容布局（英文在前、中文在后），避免播放器同时间戳双行只显示最后一行。
    """
    headers, lines = parse_lrc(original or "")
    if not lines:
        return ""

    convert = settings.lyric_zh_convert
    if convert == "t2s":
        lines = [(ts, raw_tag, to_simplified(text)) for ts, raw_tag, text in lines]
    elif convert == "s2t":
        lines = [(ts, raw_tag, to_traditional(text)) for ts, raw_tag, text in lines]

    # 平台自带译文：按时间轴对齐
    supplied_trans = _supplied_translation_map(lines, translation) if translation else {}

    layout = settings.lyric_layout
    need_machine_trans = settings.lyric_translate != "off" and layout != "original_only"
    machine_map: dict[str, str] = {}
    if need_machine_trans:
        texts = [text for ts, _, text in lines if ts >= 0 and text]
        machine_map = translate_english_lines(texts, settings.lyric_translate, log)

    time_style = "xxx" if settings.lyric_normalize_time == "xxx" else "xx"
    out: list[str] = []
    if settings.lyric_keep_headers and not settings.lyric_strip_metadata and headers:
        out.extend(_header_block(headers, convert))

    small = _SMALL_TAG if settings.lyric_small_font else ""
    sep = settings.lyric_sep or " / "

    def emit(idx: int, ts: int, raw_tag: str, content: str) -> None:
        if ts < 0:
            out.append(content)
            return
        tag = raw_tag if settings.lyric_normalize_time == "keep" and raw_tag else format_ts(ts, time_style)
        if getattr(settings, "lyric_remove_timestamps", False):
            tag = ""
        if not content:
            out.append(tag)
            return
        trans = supplied_trans.get(idx, "") or machine_map.get(content, "")
        if layout == "original_only":
            out.append(f"{tag}{content}")
            return
        if not trans or trans.strip() == content.strip():
            if layout == "translation_only" and trans:
                out.append(f"{tag}{trans}")
            else:
                out.append(f"{tag}{content}")
            return

        zh, en = _split_zh_en(content, trans)
        if layout == "translation_only":
            out.append(f"{tag}{trans}")
        elif layout == "zh_top":
            # 翻译词在上（正常字号、更大），原词在下（小字号，可选标记）
            out.append(f"{tag}{zh}")
            out.append(f"{tag}{small}{en}")
        elif layout == "en_top":
            # 第一行原词（正常字号、更大），第二行翻译词（小字号，可选标记）
            out.append(f"{tag}{en}")
            out.append(f"{tag}{small}{zh}")
        elif layout == "zh_left":
            out.append(f"{tag}{zh}{sep}{en}")
        elif layout == "en_left":
            # 歌词后接翻译词：同一个时间戳一行，兼容 mpv.net 等播放器
            out.append(f"{tag}{en}{sep}{zh}")
        else:
            out.append(f"{tag}{content}")

    for idx, (ts, raw_tag, content) in enumerate(lines):
        emit(idx, ts, raw_tag, content)

    if settings.lyric_remove_blank:
        out = [ln for ln in out if ln.strip()]
    return "\n".join(out).strip()


def to_plain_text(lrc_text: str, keep_headers: bool = False) -> str:
    """把 LRC 转成纯文本歌词（去时间标签）。"""
    if not lrc_text:
        return ""
    headers, lines = parse_lrc(lrc_text)
    out: list[str] = []
    if keep_headers:
        out.extend(f"[{k}:{v}]" for k, v in headers)
    seen: set[str] = set()
    for ts, _, text in lines:
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return "\n".join(out).strip()


def encode_lyric(text: str, encoding_name: str) -> bytes:
    codec = codec_for(encoding_name)
    if codec == "utf-16":
        return text.encode("utf-16")
    try:
        return text.encode(codec)
    except UnicodeEncodeError:
        return text.encode(codec, "replace")


def preview_lrc(settings: Settings) -> str:
    """设置界面里的实时预览（用内置示例歌词 + 示例官方译文，默认不调用机器翻译）。"""
    return render_lyric(SAMPLE_LRC, settings, translation=SAMPLE_TRANS_LRC)

def read_lyric_file(path: str) -> str:
    """按常见编码读取 .lrc 文件内容，供界面预览/修复使用。"""
    from pathlib import Path
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "gb18030", "gbk", "gb2312", "big5"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")
