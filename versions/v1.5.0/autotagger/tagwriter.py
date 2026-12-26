# -*- coding: utf-8 -*-
"""多格式音频标签读写：FLAC / OGG / OPUS / MP3 / M4A / MP4 / WAV / AIFF / APE / WV / DSF / WMA。

写入内容：标题、艺术家、专辑、专辑艺术家、年份、音轨号、碟号、风格、作曲、作词、版权、注释、封面。
ID3 支持 7 种编码/兼容方案（ID3v2.3 UTF-16、ID3v2.4 UTF-8、GBK 老设备、ID3v1 等）。
"""
from __future__ import annotations

import base64
import os
import re
from pathlib import Path

import mutagen
from mutagen.flac import FLAC, Picture
from mutagen.id3 import (APIC, COMM, ID3, TALB, TCOM, TCON, TCOP, TDRC, TEXT,
                         TIT2, TPE1, TPE2, TPOS, TRCK, USLT)
from mutagen.mp4 import MP4, MP4Cover, MP4FreeForm
from mutagen.oggopus import OggOpus
from mutagen.oggvorbis import OggVorbis
from mutagen.wave import WAVE
from mutagen.aiff import AIFF

from .models import TrackInfo
from .sources import image_mime
from .textutil import parse_filename, format_duration

try:
    from mutagen.apev2 import APEv2, APEv2File, BINARY
    _HAS_APE = True
except Exception:  # noqa: BLE001
    _HAS_APE = False

try:
    from mutagen.dsf import DSF
    _HAS_DSF = True
except Exception:  # noqa: BLE001
    _HAS_DSF = False

try:
    from mutagen.asf import ASF, ASFByteArrayAttribute
    _HAS_ASF = True
except Exception:  # noqa: BLE001
    _HAS_ASF = False


SUPPORTED_EXTS = {
    ".flac", ".ogg", ".oga", ".opus", ".mp3", ".m4a", ".mp4", ".mp4a",
    ".wav", ".aiff", ".aif", ".ape", ".wv", ".dsf", ".wma",
}
FORMAT_LABELS = {
    ".flac": "FLAC", ".ogg": "OGG", ".oga": "OGG", ".opus": "OPUS", ".mp3": "MP3",
    ".m4a": "M4A", ".mp4": "MP4", ".mp4a": "M4A", ".wav": "WAV", ".aiff": "AIFF",
    ".aif": "AIFF", ".ape": "APE", ".wv": "WV", ".dsf": "DSF", ".wma": "WMA",
}
WRITABLE_EXTS = {".flac", ".ogg", ".oga", ".opus", ".mp3", ".m4a", ".mp4", ".mp4a",
                 ".wav", ".aiff", ".aif", ".dsf", ".wma", ".ape", ".wv"}


# ================================================================ 读取

def _first(value) -> str:
    if not value:
        return ""
    if isinstance(value, (list, tuple)):
        return str(value[0]) if value else ""
    return str(value)


def _fix_mojibake(text: str) -> str:
    """老 ID3v1/GBK 标签被当 Latin-1 读出来时，尝试按 GBK 还原中文。"""
    if not text:
        return text
    if any(ord(ch) >= 128 for ch in text) and all(ord(ch) < 256 for ch in text):
        try:
            fixed = text.encode("latin-1").decode("gbk")
            if any("\u4e00" <= ch <= "\u9fff" for ch in fixed):
                return fixed
        except Exception:  # noqa: BLE001
            pass
    return text


def read_track(path: str) -> TrackInfo:
    p = Path(path)
    info = TrackInfo(path=str(p), name=p.name, fmt=FORMAT_LABELS.get(p.suffix.lower(), p.suffix.upper().lstrip(".")))
    try:
        info.size = p.stat().st_size
    except OSError:
        pass

    audio = None
    try:
        audio = mutagen.File(str(p))
    except Exception:  # noqa: BLE001
        audio = None

    if audio is not None:
        stream = getattr(audio, "info", None)
        if stream is not None:
            info.duration = float(getattr(stream, "length", 0) or 0)
            info.bitrate = int(getattr(stream, "bitrate", 0) or 0)
            info.sample_rate = int(getattr(stream, "sample_rate", 0) or 0)
            info.channels = int(getattr(stream, "channels", 0) or 0)
            info.bits = int(getattr(stream, "bits_per_sample", 0) or 0)
        info.codec = type(audio).__name__

    try:
        easy = mutagen.File(str(p), easy=True)
    except Exception:  # noqa: BLE001
        easy = None
    if easy is not None:
        def g(key: str) -> str:
            return _fix_mojibake(_first(easy.get(key)).strip())

        info.title = g("title")
        info.artist = g("artist")
        info.album = g("album")
        info.album_artist = g("albumartist") or g("album artist")
        date = g("date") or g("year")
        m = re.search(r"(19|20)\d{2}", date)
        info.year = m.group(0) if m else ""
        info.track = g("tracknumber").split("/")[0].strip()
        info.disc = g("discnumber").split("/")[0].strip()
        info.genre = g("genre")
        info.composer = g("composer")
        info.lyricist = g("lyricist")
        info.comment = g("comment") or g("description")
        info.copyright = g("copyright")
        info.has_tags = bool(info.title or info.artist or info.album)

    # easy=True 对 WAV / AIFF / DSF 等容器读不到 ID3 帧，直接解析原始 ID3
    if audio is not None and getattr(audio, "tags", None) is not None:
        raw_tags = audio.tags
        if isinstance(raw_tags, ID3):
            def frame(frame_id: str) -> str:
                f = raw_tags.get(frame_id)
                if f is None:
                    return ""
                try:
                    return _fix_mojibake(" ".join(str(x) for x in f.text).strip())
                except Exception:  # noqa: BLE001
                    return ""

            info.title = info.title or frame("TIT2")
            info.artist = info.artist or frame("TPE1")
            info.album = info.album or frame("TALB")
            info.album_artist = info.album_artist or frame("TPE2")
            if not info.year:
                ym = re.search(r"(19|20)\d{2}", frame("TDRC") or frame("TYER"))
                info.year = ym.group(0) if ym else ""
            info.track = info.track or frame("TRCK").split("/")[0].strip()
            info.disc = info.disc or frame("TPOS").split("/")[0].strip()
            info.genre = info.genre or frame("TCON")
            info.composer = info.composer or frame("TCOM")
            info.lyricist = info.lyricist or frame("TEXT")
            info.copyright = info.copyright or frame("TCOP")
            if not info.comment:
                comm = raw_tags.get("COMM::eng") or raw_tags.get("COMM")
                if comm is not None:
                    try:
                        info.comment = " ".join(str(x) for x in comm.text).strip()
                    except Exception:  # noqa: BLE001
                        pass
            info.has_tags = bool(info.title or info.artist or info.album)

    # 搜索线索：文件名「歌名 - 歌手」优先（兼容反序）；已有标签次之（旧标签可能被别的软件写错）；
    # 再补充「去掉括号版本的核心歌名 + 歌手」（解决带 (Live)/(影视版) 后缀时 QQ/网易云搜不到的问题）。
    from .textutil import filename_hypotheses, core_title
    file_title, file_artist = parse_filename(p.stem)
    variants = filename_hypotheses(p.stem)
    split_ok = bool(file_artist)
    round1: list[tuple[str, str]] = []
    extra: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(lst: list, t: str, a: str) -> None:
        t = (t or "").strip()
        a = (a or "").strip()
        q = (t, a)
        if t and q not in seen:
            seen.add(q)
            lst.append(q)

    if split_ok:
        add(round1, file_title, file_artist)      # 歌名 - 歌手（国内常见）
        add(round1, file_artist, file_title)      # 歌手 - 歌名（另一种常见写法）
    elif info.title and info.artist:
        add(round1, info.title, info.artist)
    else:
        add(round1, file_title, file_artist or info.artist)
    for t, a in list(round1):
        ct = core_title(t)
        if ct and ct != t:
            add(round1, ct, a)
    # 已有标签：文件名拆得出歌名+歌手时放到后备，拆不出时已在第一轮
    if info.title and info.artist:
        add(extra, info.title, info.artist)
    for t, a in variants:
        add(extra, t, a)
    for t, _a in variants:
        add(extra, t, "")
    if info.title:
        add(extra, info.title, "")
    for t, _a in list(round1):
        add(extra, t, "")

    round1 = round1[:3]
    queries = round1 + extra[:6]
    info.search_round1 = round1
    info.search_queries = queries
    info.search_title, info.search_artist = round1[0]
    hints: list[str] = []
    for _t, a in queries:
        if a and a not in hints:
            hints.append(a)
    if info.artist and info.artist not in hints:
        hints.append(info.artist)
    info.artist_hints = hints
    if not info.title:
        info.title = file_title
    if not info.artist:
        info.artist = file_artist
    return info


# ================================================================ 写入辅助

def _norm_fields(meta: dict) -> dict:
    """只保留非空字段，统一成字符串。"""
    out = {}
    for key in ("title", "artist", "album", "album_artist", "year", "track", "track_total",
                "disc", "disc_total", "genre", "composer", "lyricist", "copyright", "comment",
                "lyrics"):
        value = meta.get(key)
        if value is None:
            continue
        text = str(value).strip()
        if text:
            out[key] = text
    return out


def _track_pair(fields: dict, num_key: str, total_key: str) -> str:
    num = fields.get(num_key, "")
    total = fields.get(total_key, "")
    if num and total:
        return f"{num}/{total}"
    return num


def _image_size(data: bytes) -> tuple[int, int]:
    """从图片头解析宽高（不整图解码，很快）；解析不了返回 (0, 0)。"""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if data[:3] == b"GIF" and len(data) >= 10:
            return int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
            chunk = data[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
                return w, h
            if chunk == b"VP8 " and len(data) >= 30:
                return (int.from_bytes(data[26:28], "little") & 0x3FFF,
                        int.from_bytes(data[28:30], "little") & 0x3FFF)
        if data[:2] == b"\xff\xd8":
            i = 2
            n = len(data)
            while i + 3 < n:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
                    i += 2
                    continue
                seg_len = int.from_bytes(data[i + 2:i + 4], "big")
                if seg_len < 2:
                    break
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    if i + 8 < n:
                        h = int.from_bytes(data[i + 5:i + 7], "big")
                        w = int.from_bytes(data[i + 7:i + 9], "big")
                        return w, h
                    break
                i += 2 + seg_len
    except Exception:  # noqa: BLE001
        pass
    return 0, 0


def _build_picture(data: bytes, desc: str = "Cover") -> Picture:
    pic = Picture()
    pic.type = 3
    pic.mime = image_mime(data) or "image/jpeg"
    pic.desc = desc
    pic.width, pic.height = _image_size(data)
    pic.depth = 24
    pic.data = data
    return pic


# ------------------------------------------------ ID3（MP3 / WAV / AIFF / DSF）

def _id3_text(text: str, mode: str) -> tuple[str, int]:
    """返回 (写进 frame 的文本, ID3 encoding)。gbk 用 latin-1 壳写字节，读取端按 GBK 还原。"""
    if mode == "utf8":
        return text, 3
    if mode == "utf16":
        return text, 1
    if mode == "gbk":
        return text.encode("gbk", "replace").decode("latin-1"), 0
    return text.encode("latin-1", "replace").decode("latin-1"), 0  # latin1


def _apply_id3(tags: ID3, fields: dict, cover: bytes, mode: str) -> None:
    def set_frame(frame_id: str, frame) -> None:
        tags.delall(frame_id)
        tags.add(frame)

    if "title" in fields:
        t, e = _id3_text(fields["title"], mode)
        set_frame("TIT2", TIT2(encoding=e, text=[t]))
    if "artist" in fields:
        t, e = _id3_text(fields["artist"], mode)
        set_frame("TPE1", TPE1(encoding=e, text=[t]))
    if "album" in fields:
        t, e = _id3_text(fields["album"], mode)
        set_frame("TALB", TALB(encoding=e, text=[t]))
    if "album_artist" in fields:
        t, e = _id3_text(fields["album_artist"], mode)
        set_frame("TPE2", TPE2(encoding=e, text=[t]))
    if "year" in fields:
        t, e = _id3_text(fields["year"], mode)
        set_frame("TDRC", TDRC(encoding=e, text=[t]))
    if fields.get("track"):
        t, e = _id3_text(_track_pair(fields, "track", "track_total"), mode)
        set_frame("TRCK", TRCK(encoding=e, text=[t]))
    if fields.get("disc"):
        t, e = _id3_text(_track_pair(fields, "disc", "disc_total"), mode)
        set_frame("TPOS", TPOS(encoding=e, text=[t]))
    if "genre" in fields:
        t, e = _id3_text(fields["genre"], mode)
        set_frame("TCON", TCON(encoding=e, text=[t]))
    if "composer" in fields:
        t, e = _id3_text(fields["composer"], mode)
        set_frame("TCOM", TCOM(encoding=e, text=[t]))
    if "lyricist" in fields:
        t, e = _id3_text(fields["lyricist"], mode)
        set_frame("TEXT", TEXT(encoding=e, text=[t]))
    if "copyright" in fields:
        t, e = _id3_text(fields["copyright"], mode)
        set_frame("TCOP", TCOP(encoding=e, text=[t]))
    if "comment" in fields:
        t, e = _id3_text(fields["comment"], mode)
        tags.delall("COMM")
        tags.add(COMM(encoding=e, lang="eng", desc="", text=[t]))
    if "lyrics" in fields:
        t, e = _id3_text(fields["lyrics"], mode)
        tags.delall("USLT")
        tags.add(USLT(encoding=e, lang="eng", desc="", text=t))
    if cover:
        tags.delall("APIC")
        tags.add(APIC(encoding=3, mime=image_mime(cover) or "image/jpeg", type=3,
                      desc="Cover", data=cover))


def _write_id3v1(path: str, fields: dict, encoding: str = "gbk") -> None:
    """手写 ID3v1（最后 128 字节），用于老设备兼容；encoding: gbk / latin1。"""
    codec = "gbk" if encoding == "gbk" else "latin-1"

    def pack(text: str, length: int) -> bytes:
        raw = (text or "").encode(codec, "replace")[:length]
        return raw + b"\x00" * (length - len(raw))

    data = bytearray(Path(path).read_bytes())
    if len(data) >= 128 and data[-128:-125] == b"TAG":
        del data[-128:]
    track = ""
    if fields.get("track"):
        try:
            track = str(int(str(fields["track"]).split("/")[0]))
        except Exception:  # noqa: BLE001
            track = ""
    comment = (fields.get("comment") or "") if not track else ""
    if track:
        comment_bytes = pack(comment, 28) + b"\x00" + bytes([min(255, int(track))])
    else:
        comment_bytes = pack(comment, 30)
    tag = (b"TAG"
           + pack(fields.get("title", ""), 30)
           + pack(fields.get("artist", ""), 30)
           + pack(fields.get("album", ""), 30)
           + pack(fields.get("year", ""), 4)
           + comment_bytes
           + b"\xff")
    data.extend(tag)
    Path(path).write_bytes(bytes(data))


def _write_mp3(path: str, fields: dict, cover: bytes, plan: str) -> None:
    if plan in ("v1_gbk", "v1_latin1"):
        # 只留 ID3v1：先删掉旧 ID3v2
        try:
            ID3(path).delete(path)
        except Exception:  # noqa: BLE001
            pass
        _write_id3v1(path, fields, "gbk" if plan == "v1_gbk" else "latin1")
        return

    if plan == "v24_utf8":
        mode, v2 = "utf8", 4
    elif plan == "v23_gbk":
        mode, v2 = "gbk", 3
    elif plan == "v23_latin1":
        mode, v2 = "latin1", 3
    else:  # v23_utf16 / v23_utf16_v1
        mode, v2 = "utf16", 3

    try:
        tags = ID3(path)
    except Exception:  # noqa: BLE001
        tags = ID3()
    _apply_id3(tags, fields, cover, mode)
    tags.save(path, v2_version=v2, v1=0)

    if plan == "v23_utf16_v1":
        _write_id3v1(path, fields, "gbk")


# ------------------------------------------------ Vorbis Comment（FLAC / OGG / OPUS）

def _vorbis_key_map(fields: dict) -> dict:
    mapping = {
        "title": "title", "artist": "artist", "album": "album",
        "album_artist": "albumartist", "year": "date", "genre": "genre",
        "composer": "composer", "lyricist": "lyricist", "copyright": "copyright",
        "comment": "comment", "lyrics": "lyrics",
    }
    out = {}
    for src, dst in mapping.items():
        if fields.get(src):
            out[dst] = fields[src]
    track = _track_pair(fields, "track", "track_total")
    if track:
        out["tracknumber"] = track
    disc = _track_pair(fields, "disc", "disc_total")
    if disc:
        out["discnumber"] = disc
    return out


def _write_flac(path: str, fields: dict, cover: bytes) -> None:
    audio = FLAC(path)
    if audio.tags is None:
        audio.add_tags()
    for key, value in _vorbis_key_map(fields).items():
        audio[key] = [value]
    if cover:
        audio.clear_pictures()
        audio.add_picture(_build_picture(cover))
    audio.save()


def _write_ogg(path: str, fields: dict, cover: bytes, opus: bool = False) -> None:
    audio = OggOpus(path) if opus else OggVorbis(path)
    if audio.tags is None:
        audio.add_tags()
    for key, value in _vorbis_key_map(fields).items():
        audio[key] = [value]
    if cover:
        audio.pop("metadata_block_picture", None)
        audio.pop("coverart", None)
        audio["metadata_block_picture"] = [
            base64.b64encode(_build_picture(cover).write()).decode("ascii")
        ]
    audio.save()


# ------------------------------------------------ MP4 / M4A

def _write_mp4(path: str, fields: dict, cover: bytes) -> None:
    audio = MP4(path)
    if audio.tags is None:
        audio.add_tags()
    tags = audio.tags
    simple = {
        "title": "\xa9nam", "artist": "\xa9ART", "album": "\xa9alb",
        "album_artist": "aART", "year": "\xa9day", "genre": "\xa9gen",
        "composer": "\xa9wrt", "copyright": "cprt", "comment": "\xa9cmt",
        "lyrics": "\xa9lyr",
    }
    for key, atom in simple.items():
        if fields.get(key):
            tags[atom] = [fields[key]]
    if fields.get("lyricist"):
        # MP4 没有标准“作词人”atom；©lyr 是歌词，作词人用标准 iTunes freeform 标签保存
        tags["----:com.apple.iTunes:LYRICIST"] = [
            MP4FreeForm(fields["lyricist"].encode("utf-8"), dataformat=1)
        ]
    if fields.get("track"):
        try:
            tags["trkn"] = [(int(fields["track"]), int(fields.get("track_total") or 0))]
        except Exception:  # noqa: BLE001
            pass
    if fields.get("disc"):
        try:
            tags["disk"] = [(int(fields["disc"]), int(fields.get("disc_total") or 0))]
        except Exception:  # noqa: BLE001
            pass
    if cover:
        fmt = MP4Cover.FORMAT_PNG if image_mime(cover) == "image/png" else MP4Cover.FORMAT_JPEG
        tags["covr"] = [MP4Cover(cover, imageformat=fmt)]
    audio.save()


# ------------------------------------------------ WAV / AIFF / DSF（ID3）

def _write_id3_container(path: str, fields: dict, cover: bytes, plan: str, ext: str) -> None:
    mode = "utf8"
    if plan == "v23_gbk":
        mode = "gbk"
    elif plan == "v23_latin1":
        mode = "latin1"
    elif plan.startswith("v23_utf16") or plan.startswith("v1_"):
        mode = "utf16"
    if ext == ".wav":
        audio = WAVE(path)
    elif ext == ".dsf":
        audio = DSF(path)
    else:
        audio = AIFF(path)
    if audio.tags is None:
        audio.add_tags()
    _apply_id3(audio.tags, fields, cover, mode)
    if isinstance(audio.tags, ID3):
        audio.save(v2_version=4 if plan == "v24_utf8" else 3)


# ------------------------------------------------ APEv2（APE / WV）

def _write_ape(path: str, fields: dict, cover: bytes) -> None:
    audio = APEv2File(path)
    if audio.tags is None:
        audio.add_tags()
    tags = audio.tags
    mapping = {
        "title": "Title", "artist": "Artist", "album": "Album",
        "album_artist": "Album Artist", "year": "Year", "genre": "Genre",
        "composer": "Composer", "lyricist": "Lyricist", "copyright": "Copyright",
        "comment": "Comment", "lyrics": "Lyrics",
    }
    for key, ape_key in mapping.items():
        if fields.get(key):
            tags[ape_key] = fields[key]
            if ape_key in tags:
                tags[ape_key] = str(tags[ape_key])
    track = _track_pair(fields, "track", "track_total")
    if track:
        tags["Track"] = track
    disc = _track_pair(fields, "disc", "disc_total")
    if disc:
        tags["Disc"] = disc
    if cover:
        ext = "jpg" if image_mime(cover) != "image/png" else "png"
        tags["Cover Art (Front)"] = f"Cover.{ext}".encode("ascii") + b"\x00" + cover
    audio.save()


# ------------------------------------------------ WMA / ASF

def _write_asf(path: str, fields: dict, cover: bytes) -> None:
    audio = ASF(path)
    tags = audio.tags
    mapping = {
        "title": "Title", "artist": "Author", "album": "WM/AlbumTitle",
        "album_artist": "WM/AlbumArtist", "year": "WM/Year", "genre": "WM/Genre",
        "composer": "WM/Composer", "lyricist": "WM/Lyricist",
        "copyright": "Copyright", "comment": "Description", "lyrics": "WM/Lyrics",
    }
    for key, asf_key in mapping.items():
        if fields.get(key):
            tags[asf_key] = [fields[key]]
    if fields.get("track"):
        tags["WM/TrackNumber"] = [_track_pair(fields, "track", "track_total")]
    if fields.get("disc"):
        tags["WM/PartOfSet"] = [_track_pair(fields, "disc", "disc_total")]
    if cover and _HAS_ASF:
        mime = image_mime(cover) or "image/jpeg"
        pic = b"\x03\x00" + len(cover).to_bytes(4, "little") + cover + mime.encode("utf-16-le") + b"\x00\x00"
        tags["WM/Picture"] = [ASFByteArrayAttribute(pic)]
    audio.save()


# ================================================================ 对外入口

def write_tags(path: str, meta: dict, cover: bytes, plan: str) -> list[str]:
    """把 meta 字段（及封面）写进音频文件，返回实际写入的字段列表。失败抛异常。"""
    ext = Path(path).suffix.lower()
    fields = _norm_fields(meta)
    if ext not in WRITABLE_EXTS:
        raise RuntimeError(f"该格式暂不支持写入标签: {ext}")

    if ext == ".mp3":
        _write_mp3(path, fields, cover, plan)
    elif ext == ".flac":
        _write_flac(path, fields, cover)
    elif ext in (".ogg", ".oga"):
        _write_ogg(path, fields, cover, opus=False)
    elif ext == ".opus":
        _write_ogg(path, fields, cover, opus=True)
    elif ext in (".m4a", ".mp4", ".mp4a"):
        _write_mp4(path, fields, cover)
    elif ext in (".wav", ".aiff", ".aif", ".dsf"):
        _write_id3_container(path, fields, cover, plan, ext)
    elif ext in (".ape", ".wv") and _HAS_APE:
        _write_ape(path, fields, cover)
    elif ext == ".wma" and _HAS_ASF:
        _write_asf(path, fields, cover)
    else:
        raise RuntimeError(f"该格式暂不支持写入标签: {ext}")
    return list(fields.keys()) + (["cover"] if cover else [])


def cover_extension(data: bytes) -> str:
    return {"image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}.get(image_mime(data), ".jpg")

def read_embedded_cover(path: str) -> bytes:
    """读取音频里已内嵌的封面（FLAC PICTURE / ID3 APIC / MP4 covr / OGG METADATA_BLOCK_PICTURE）。"""
    try:
        audio = mutagen.File(str(path))
    except Exception:  # noqa: BLE001
        return b""
    if audio is None:
        return b""
    try:
        pics = getattr(audio, "pictures", None)
        if pics:
            data = getattr(pics[0], "data", b"")
            if data:
                return bytes(data)
    except Exception:  # noqa: BLE001
        pass
    tags = getattr(audio, "tags", None)
    if tags is None:
        return b""
    try:
        if isinstance(tags, ID3):
            apics = tags.getall("APIC")
            if apics:
                return bytes(apics[0].data)
            return b""
        if isinstance(tags, MP4):
            covr = tags.get("covr")
            if covr:
                return bytes(covr[0])
            return b""
        # OGG / OPUS 的 METADATA_BLOCK_PICTURE
        mbp = tags.get("metadata_block_picture") if hasattr(tags, "get") else None
        if mbp:
            raw = mbp[0] if isinstance(mbp, (list, tuple)) else mbp
            if isinstance(raw, bytes):
                raw = raw.decode("ascii", "ignore")
            pic = Picture(base64.b64decode(raw))
            return bytes(pic.data or b"")
        # ASF WM/Picture
        if hasattr(tags, "get"):
            wm = tags.get("WM/Picture")
            if wm:
                first = wm[0] if isinstance(wm, (list, tuple)) else wm
                data = getattr(first, "value", None)
                if isinstance(data, (bytes, bytearray)):  # ASF picture 结构里数据在末尾，直接兜底
                    return bytes(data)
    except Exception:  # noqa: BLE001
        pass
    return b""


def clear_tags(path: str, plan: str = "v23_utf16") -> None:
    """清除音频文件中所有可写标签与内嵌封面（保留音频流）。"""
    ext = Path(path).suffix.lower()
    if ext not in WRITABLE_EXTS:
        raise RuntimeError(f"该格式暂不支持写入标签: {ext}")
    if ext == ".mp3":
        try:
            ID3(path).delete(path)
        except Exception:  # noqa: BLE001
            pass
        try:
            audio = mutagen.File(str(path))
            if audio is not None:
                if getattr(audio, "tags", None) is not None:
                    audio.delete()
                audio.save()
        except Exception:  # noqa: BLE001
            pass
        return
    audio = mutagen.File(str(path))
    if audio is None:
        raise RuntimeError("无法打开音频文件")
    if hasattr(audio, "clear_pictures"):
        try:
            audio.clear_pictures()
        except Exception:  # noqa: BLE001
            pass
    try:
        if getattr(audio, "tags", None) is not None:
            try:
                audio.tags.clear()
            except Exception:  # noqa: BLE001
                pass
            try:
                audio.delete()
            except Exception:  # noqa: BLE001
                pass
        audio.save()
    except Exception as exc:  # noqa: BLE001
        # WAV/AIFF/DSF 等 ID3 容器走原始 ID3 删除
        try:
            raw = mutagen.File(str(path))
            tags = getattr(raw, "tags", None)
            if isinstance(tags, ID3):
                tags.delete(path)
                return
        except Exception:  # noqa: BLE001
            pass
        raise exc
