# -*- coding: utf-8 -*-
"""全网公开音乐接口封装：多平台元数据搜索、封面、歌词。

元数据源：QQ音乐 / 酷狗音乐 / 网易云音乐 / iTunes / MusicBrainz / 酷我音乐 / Deezer
歌词源　：QQ音乐 / 网易云音乐 / 酷狗音乐 / LRCLIB
全部为平台公开网页接口，不需要登录或 API Key。
"""
from __future__ import annotations

import ast
import base64
import html
import json
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from .models import make_candidate
from .textutil import norm_text, similarity, artist_similarity, core_title, has_alt_version

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

SOURCE_PRIOR = {
    "QQ音乐": 0.030, "网易云音乐": 0.030, "酷狗音乐": 0.024,
    "iTunes": 0.020, "MusicBrainz": 0.018, "酷我音乐": 0.012, "Deezer": 0.016,
}


# ================================================================ HTTP

def _http(url: str, headers: dict | None = None, data: bytes | None = None,
          timeout: float = 12, retries: int = 1) -> bytes:
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries:
                time.sleep(0.3 * (attempt + 1))
    raise last if last else RuntimeError("http failed")


def http_json(url: str, headers: dict | None = None, data: bytes | None = None,
              timeout: float = 12):
    raw = _http(url, headers=headers, data=data, timeout=timeout)
    return json.loads(raw.decode("utf-8", "replace"))


# ================================================================ QQ 音乐

QQ_HEADERS = {"Referer": "https://y.qq.com/"}
_qq_detail_cache: dict[str, dict] = {}
_qq_lyric_cache: dict[str, tuple[str, str]] = {}
_qq_lock = threading.Lock()


def qq_song_detail(mid: str, timeout: float) -> dict:
    with _qq_lock:
        if mid in _qq_detail_cache:
            return _qq_detail_cache[mid]
    out: dict = {}
    try:
        url = ("https://c.y.qq.com/v8/fcg-bin/fcg_play_single_song.fcg"
               f"?songmid={urllib.parse.quote(mid)}&format=json&platform=yqq&needNewCode=1")
        payload = http_json(url, headers=QQ_HEADERS, timeout=timeout)
        songs = payload.get("data") or []
        if isinstance(songs, dict):
            songs = [songs]
        if songs:
            song = songs[0]
            album = song.get("album") or {}
            singers = "/".join(s.get("name", "") for s in (song.get("singer") or []) if s.get("name"))
            out = {
                "title": song.get("title") or song.get("name") or "",
                "artist": singers,
                "album": album.get("name") or album.get("title") or "",
                "album_mid": album.get("mid") or "",
                "year": (album.get("time_public") or "")[:4],
                "duration": float(song.get("interval") or 0),
            }
    except Exception:  # noqa: BLE001
        pass
    with _qq_lock:
        _qq_detail_cache[mid] = out
    return out


def qq_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = ("https://c.y.qq.com/splcloud/fcgi-bin/smartbox_new.fcg?key="
           + urllib.parse.quote(keyword)
           + "&format=json&inCharset=utf-8&outCharset=utf-8")
    payload = http_json(url, headers=QQ_HEADERS, timeout=timeout)
    items = ((payload.get("data") or {}).get("song") or {}).get("itemlist") or []
    out = []
    for item in items[:4]:
        mid = item.get("mid") or ""
        if not mid:
            continue
        detail = qq_song_detail(mid, timeout)
        album_mid = detail.get("album_mid") or ""
        covers = [f"https://y.qq.com/music/photo_new/T002R{size}x{size}M000{album_mid}.jpg"
                  for size in (800, 500, 300)] if album_mid else []
        out.append(make_candidate(
            source="QQ音乐",
            title=detail.get("title") or item.get("name") or "",
            artist=detail.get("artist") or item.get("singer") or "",
            album=detail.get("album") or "",
            year=detail.get("year") or "",
            duration=detail.get("duration") or 0.0,
            cover_urls=covers,
            lyric_ref={"qq_mid": mid},
        ))
    return out


def qq_lyric_bundle(mid: str, timeout: float) -> tuple[str, str]:
    """返回 (原版歌词 lyric, 平台自带译文 trans)。QQ 的 trans 可能为空。"""
    if not mid:
        return "", ""
    with _qq_lock:
        if mid in _qq_lyric_cache:
            return _qq_lyric_cache[mid]
    url = ("https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg"
           f"?songmid={urllib.parse.quote(mid)}&format=json&nobase64=1&g_tk=5381")
    payload = http_json(url, headers=QQ_HEADERS, timeout=timeout)
    original = html.unescape(payload.get("lyric") or "")
    trans = html.unescape(payload.get("trans") or "")
    with _qq_lock:
        _qq_lyric_cache[mid] = (original, trans)
    return original, trans


def qq_lyric(mid: str, timeout: float) -> str:
    return qq_lyric_bundle(mid, timeout)[0]


# ================================================================ 酷狗音乐

KG_HEADERS = {"Referer": "https://www.kugou.com/"}
_kg_info_cache: dict[str, dict] = {}
_kg_lock = threading.Lock()


def kugou_song_info(file_hash: str, timeout: float) -> dict:
    with _kg_lock:
        if file_hash in _kg_info_cache:
            return _kg_info_cache[file_hash]
    out: dict = {}
    try:
        url = ("https://m.kugou.com/app/i/getSongInfo.php?cmd=playInfo&hash="
               + urllib.parse.quote(file_hash))
        payload = http_json(url, headers=KG_HEADERS, timeout=timeout)
        out = {
            "song": payload.get("songName") or "",
            "singer": payload.get("singerName") or "",
            "album": payload.get("album_name") or "",
            "album_img": payload.get("album_img") or "",
            "genre": "",
        }
    except Exception:  # noqa: BLE001
        pass
    with _kg_lock:
        _kg_info_cache[file_hash] = out
    return out


def kugou_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = ("https://songsearch.kugou.com/song_search_v2?keyword="
           + urllib.parse.quote(keyword)
           + "&page=1&pagesize=10&platform=WebFilter&userid=-1&clientver=2000")
    payload = http_json(url, headers=KG_HEADERS, timeout=timeout)
    lists = ((payload.get("data") or {}).get("lists")) or []
    out = []
    for item in lists[:10]:
        singer = item.get("SingerName") or ""
        filename = item.get("FileName") or ""
        name = filename
        if singer and filename.startswith(singer + " - "):
            name = filename[len(singer) + 3:]
        elif " - " in filename:
            name = filename.split(" - ", 1)[1]
        out.append(make_candidate(
            source="酷狗音乐",
            title=name,
            artist=singer,
            album=item.get("AlbumName") or "",
            duration=float(item.get("Duration") or 0),
            lyric_ref={"kg_hash": item.get("FileHash") or ""},
        ))
    return out


def kugou_cover(candidate: dict, timeout: float) -> list[str]:
    info = kugou_song_info((candidate.get("lyric_ref") or {}).get("kg_hash") or "", timeout)
    img = info.get("album_img") or ""
    if not img:
        return []
    if "{size}" in img:
        return [img.replace("{size}", str(size)) for size in (400, 240)]
    return [img]


def kugou_lyric(title: str, artist: str, duration: float, timeout: float) -> str:
    """酷狗歌词：候选列表没有歌名，用「时长最接近」挑候选（需要在 6 秒内）。
    带括号后缀（如 (Live)）搜不到时，自动用去掉括号的核心歌名再试一次。"""
    if not duration:
        return ""
    titles = [title]
    ct = core_title(title)
    if ct and ct != title:
        titles.append(ct)
    artists = _artist_search_variants(artist)
    for one_title in titles:
        for one_artist in artists:
            keyword = f"{one_title} {one_artist}".strip()
            try:
                url = "https://krcs.kugou.com/search?" + urllib.parse.urlencode({
                    "ver": 1, "man": "yes", "client": "mobi", "keyword": keyword,
                })
                payload = http_json(url, headers=KG_HEADERS, timeout=timeout)
            except Exception:  # noqa: BLE001
                continue
            cands = payload.get("candidates") or []
            best = None
            best_diff = 6.5
            for cand in cands:
                try:
                    diff = abs(float(cand.get("duration") or 0) / 1000.0 - duration)
                except Exception:  # noqa: BLE001
                    continue
                if diff < best_diff:
                    best_diff, best = diff, cand
            if best is None:
                continue
            dl = "https://lyrics.kugou.com/download?" + urllib.parse.urlencode({
                "ver": 1, "client": "pc", "id": best.get("id"),
                "accesskey": best.get("accesskey"), "fmt": "lrc", "charset": "utf8",
            })
            try:
                d = http_json(dl, headers=KG_HEADERS, timeout=timeout)
                text = base64.b64decode(d.get("content") or "").decode("utf-8", "replace")
                if lyric_valid(clean_lyric(text)):
                    return text
            except Exception:  # noqa: BLE001
                continue
    return ""


def _artist_search_variants(artist: str) -> list[str]:
    """多歌手时生成搜索用的歌手写法：完整写法、第一个分隔出的歌手、第一个空格前的歌手。"""
    a = (artist or "").strip()
    out: list[str] = []
    if a:
        out.append(a)
    first = ""
    parts = re.split(r"\s*(?:/|、|,|，|&|;|；|\bfeat\.?\b)\s*", a, flags=re.I)
    if len(parts) > 1:
        first = parts[0].strip()
    elif " " in a:
        first = a.split(" ")[0].strip()
    if first and len(first) >= 2 and first not in out:
        out.append(first)
    return out or [""]


# ================================================================ 网易云音乐

NE_HEADERS = {"Referer": "https://music.163.com/"}
_ne_detail_cache: dict[int, dict] = {}
_ne_lyric_cache: dict[int, tuple[str, str]] = {}
_ne_lock = threading.Lock()


def ne_song_detail(song_id: int, timeout: float) -> dict:
    with _ne_lock:
        if song_id in _ne_detail_cache:
            return _ne_detail_cache[song_id]
    out: dict = {}
    try:
        ids = urllib.parse.quote(json.dumps([song_id]))
        url = f"https://music.163.com/api/song/detail/?id={song_id}&ids={ids}"
        payload = http_json(url, headers=NE_HEADERS, timeout=timeout)
        songs = payload.get("songs") or []
        if songs:
            song = songs[0]
            album = song.get("album") or {}
            artists = "/".join(a.get("name", "") for a in (song.get("artists") or []) if a.get("name"))
            publish = album.get("publishTime") or 0
            year = ""
            if publish:
                try:
                    year = time.strftime("%Y", time.gmtime(publish / 1000))
                except Exception:  # noqa: BLE001
                    year = ""
            pic = album.get("picUrl") or ""
            out = {
                "title": song.get("name") or "",
                "artist": artists,
                "album": album.get("name") or "",
                "year": year,
                "cover_urls": [pic + "?param=1000y1000", pic + "?param=600y600"] if pic else [],
                "duration": float((song.get("duration") or 0) / 1000.0),
            }
    except Exception:  # noqa: BLE001
        pass
    with _ne_lock:
        _ne_detail_cache[song_id] = out
    return out


def ne_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = "https://music.163.com/api/search/get/web"
    data = urllib.parse.urlencode({"s": keyword, "type": 1, "limit": 20, "offset": 0}).encode("utf-8")
    payload = http_json(url, headers=NE_HEADERS, data=data, timeout=timeout)
    songs = ((payload.get("result") or {}).get("songs")) or []
    out = []
    for song in songs[:20]:
        song_id = song.get("id")
        if not song_id:
            continue
        artists = "/".join(a.get("name", "") for a in (song.get("artists") or []) if a.get("name"))
        album = song.get("album") or {}
        out.append(make_candidate(
            source="网易云音乐",
            title=song.get("name") or "",
            artist=artists,
            album=album.get("name") or "",
            duration=float((song.get("duration") or 0) / 1000.0),
            lyric_ref={"ne_id": int(song_id)},
        ))
    return out


def ne_lyric_bundle(song_id: int, timeout: float) -> tuple[str, str]:
    """返回 (原版歌词 lrc.lyric, 平台自带中文译文 tlyric.lyric)。"""
    if not song_id:
        return "", ""
    with _ne_lock:
        if song_id in _ne_lyric_cache:
            return _ne_lyric_cache[song_id]
    url = f"https://music.163.com/api/song/lyric?id={song_id}&lv=1&kv=1&tv=-1"
    payload = http_json(url, headers=NE_HEADERS, timeout=timeout)
    original = ((payload.get("lrc") or {}).get("lyric")) or ""
    trans = ((payload.get("tlyric") or {}).get("lyric")) or ""
    with _ne_lock:
        _ne_lyric_cache[song_id] = (original, trans)
    return original, trans


def ne_lyric(song_id: int, timeout: float) -> str:
    return ne_lyric_bundle(song_id, timeout)[0]


# ================================================================ iTunes

def itunes_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = ("https://itunes.apple.com/search?term=" + urllib.parse.quote(keyword)
           + "&entity=song&limit=15&country=US")
    payload = http_json(url, timeout=timeout)
    out = []
    for item in (payload.get("results") or [])[:15]:
        art100 = item.get("artworkUrl100") or ""
        art = art100.replace("100x100bb", "1000x1000bb") if art100 else ""
        release = item.get("releaseDate") or ""
        out.append(make_candidate(
            source="iTunes",
            title=item.get("trackName") or "",
            artist=item.get("artistName") or "",
            album=item.get("collectionName") or "",
            album_artist=item.get("collectionArtistName") or "",
            year=release[:4] if re.match(r"^\d{4}", release) else "",
            track=str(item.get("trackNumber") or ""),
            track_total=str(item.get("trackCount") or ""),
            disc=str(item.get("discNumber") or ""),
            disc_total=str(item.get("discCount") or ""),
            genre=item.get("primaryGenreName") or "",
            duration=float(item.get("trackTimeMillis") or 0) / 1000.0,
            cover_urls=[art] if art else [],
            copyright=item.get("copyright") or "",
            composer=item.get("composerName") or "",
        ))
    return out


# ================================================================ MusicBrainz

_mb_lock = threading.Lock()
_mb_last_call = 0.0


def _mb_rate_limit() -> None:
    """MusicBrainz 要求匿名请求每秒不超过 1 次。"""
    global _mb_last_call
    with _mb_lock:
        wait = 1.05 - (time.time() - _mb_last_call)
        if wait > 0:
            time.sleep(wait)
        _mb_last_call = time.time()


def musicbrainz_search(title: str, artist: str, timeout: float) -> list[dict]:
    def esc(text: str) -> str:
        return (text or "").replace('"', '\\"')

    query = f'recording:"{esc(title)}"'
    if artist:
        query += f' AND artist:"{esc(artist)}"'
    params = urllib.parse.urlencode({"query": query, "fmt": "json", "limit": 8})
    _mb_rate_limit()
    payload = http_json("https://musicbrainz.org/ws/2/recording?" + params,
                        headers={"User-Agent": "AutoTagger/1.0 ( https://github.com/ )"},
                        timeout=timeout)
    out = []
    for rec in (payload.get("recordings") or [])[:8]:
        name = rec.get("title") or ""
        credits = rec.get("artist-credit") or []
        artists = "/".join((c.get("name") or (c.get("artist") or {}).get("name") or "") for c in credits)
        releases = rec.get("releases") or []
        rel = releases[0] if releases else {}
        date = rel.get("date") or ""
        m = re.search(r"(19|20)\d{2}", date)
        year = m.group(0) if m else ""
        rid = rel.get("id") or ""
        track_no, disc_no = "", ""
        try:
            media = (rel.get("media") or [])[0]
            disc_no = str(media.get("position") or "")
            tracks = media.get("track") or []
            if tracks:
                track_no = str(tracks[0].get("number") or "")
        except Exception:  # noqa: BLE001
            pass
        rel_credits = rel.get("artist-credit") or []
        album_artist = "/".join((c.get("name") or (c.get("artist") or {}).get("name") or "") for c in rel_credits)
        tags = rec.get("tags") or []
        genre = tags[0].get("name", "") if tags else ""
        out.append(make_candidate(
            source="MusicBrainz",
            title=name,
            artist=artists,
            album=rel.get("title") or "",
            album_artist=album_artist,
            year=year,
            track=track_no,
            disc=disc_no,
            genre=genre,
            cover_urls=[f"https://coverartarchive.org/release/{rid}/front-800",
                        f"https://coverartarchive.org/release/{rid}/front-500"] if rid else [],
            lyric_ref={"mbid": rec.get("id") or ""},
        ))
    return out


def musicbrainz_work_credits(mbid: str, timeout: float) -> dict:
    """用 MusicBrainz 的 recording→work→artist 关系补作词/作曲（匿名限速 1 次/秒）。"""
    out = {"lyricist": "", "composer": ""}
    if not mbid:
        return out
    headers = {"User-Agent": "AutoTagger/1.2 ( https://github.com/ )"}
    try:
        _mb_rate_limit()
        rec = http_json(
            f"https://musicbrainz.org/ws/2/recording/{urllib.parse.quote(mbid)}"
            "?inc=work-rels&fmt=json", headers=headers, timeout=timeout)
    except Exception:  # noqa: BLE001
        return out
    works = []
    for rel in (rec.get("relations") or []):
        if rel.get("target-type") == "work" and isinstance(rel.get("work"), dict):
            wid = rel["work"].get("id")
            if wid and wid not in works:
                works.append(wid)
    writers: list[str] = []
    composers: list[str] = []
    lyricists: list[str] = []
    for wid in works[:2]:
        try:
            _mb_rate_limit()
            work = http_json(
                f"https://musicbrainz.org/ws/2/work/{urllib.parse.quote(wid)}"
                "?inc=artist-rels&fmt=json", headers=headers, timeout=timeout)
        except Exception:  # noqa: BLE001
            continue
        for rel in (work.get("relations") or []):
            rtype = (rel.get("type") or "").lower()
            name = (rel.get("artist") or {}).get("name") or ""
            if not name:
                continue
            if rtype in ("composer",):
                if name not in composers:
                    composers.append(name)
            elif rtype in ("lyricist",):
                if name not in lyricists:
                    lyricists.append(name)
            elif rtype in ("writer",):
                if name not in writers:
                    writers.append(name)
    if lyricists:
        out["lyricist"] = "/".join(lyricists)
    elif writers:
        out["lyricist"] = "/".join(writers)
    if composers:
        out["composer"] = "/".join(composers)
    elif writers:
        out["composer"] = "/".join(writers)
    return out


# ================================================================ 酷我音乐

def kuwo_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = "http://search.kuwo.cn/r.s?" + urllib.parse.urlencode({
        "all": keyword, "ft": "music", "itemset": "web_2013", "client": "kt",
        "pn": 0, "rn": 10, "rformat": "json", "encoding": "utf8",
    })
    raw = _http(url, headers={"Referer": "https://www.kuwo.cn/"}, timeout=timeout).decode("utf-8", "replace")
    try:
        payload = ast.literal_eval(raw)
    except Exception:  # noqa: BLE001
        payload = json.loads(raw)
    out = []
    for item in (payload.get("abslist") or [])[:10]:
        name = html.unescape(item.get("SONGNAME") or "")
        singer = html.unescape(item.get("ARTIST") or "").replace("\\u0026", "&")
        album = html.unescape(item.get("ALBUM") or "")
        release = item.get("RELEASEDATE") or ""
        m = re.search(r"(19|20)\d{2}", str(release))
        pic = item.get("web_albumpic_short") or ""
        covers = []
        if pic.startswith("http"):
            covers.append(pic)
        elif pic and "/" in pic:
            covers.append("https://img2.kuwo.cn/star/albumcover/" + pic.lstrip("/"))
        try:
            dur = float(item.get("DURATION") or 0)
        except Exception:  # noqa: BLE001
            dur = 0.0
        out.append(make_candidate(
            source="酷我音乐",
            title=name,
            artist=singer,
            album=album,
            year=m.group(0) if m else "",
            duration=dur,
            cover_urls=covers,
        ))
    return out


# ================================================================ Deezer（海外源，默认关闭）

def deezer_search(title: str, artist: str, timeout: float) -> list[dict]:
    keyword = f"{title} {artist}".strip()
    url = "https://api.deezer.com/search?" + urllib.parse.urlencode({"q": keyword, "limit": 10})
    payload = http_json(url, timeout=min(timeout, 4))
    out = []
    for item in (payload.get("data") or [])[:10]:
        album = item.get("album") or {}
        out.append(make_candidate(
            source="Deezer",
            title=item.get("title") or "",
            artist=(item.get("artist") or {}).get("name") or "",
            album=album.get("title") or "",
            duration=float(item.get("duration") or 0),
            cover_urls=[album.get("cover_xl") or album.get("cover_big") or ""] if (album.get("cover_xl") or album.get("cover_big")) else [],
            lyric_ref={"deezer_album_id": album.get("id") or 0},
        ))
    return out


def deezer_album(album_id: int, timeout: float) -> dict:
    try:
        payload = http_json(f"https://api.deezer.com/album/{album_id}", timeout=min(timeout, 6))
    except Exception:  # noqa: BLE001
        return {}
    genres = ((payload.get("genres") or {}).get("data")) or []
    return {
        "year": (payload.get("release_date") or "")[:4],
        "genre": genres[0].get("name", "") if genres else "",
        "album_artist": (payload.get("artist") or {}).get("name") or "",
        "copyright": payload.get("label") or "",
    }


# ================================================================ LRCLIB

def lrclib_search_lyric(title: str, artist: str, album: str, duration: float, timeout: float) -> str:
    params = {"track_name": title}
    if artist:
        params["artist_name"] = artist
    url = "https://lrclib.net/api/search?" + urllib.parse.urlencode(params)
    try:
        payload = http_json(url, timeout=timeout)
    except Exception:  # noqa: BLE001
        return ""
    if not isinstance(payload, list):
        return ""
    best, best_score = "", -1.0
    for item in payload[:15]:
        text = item.get("syncedLyrics") or item.get("plainLyrics") or ""
        if not text:
            continue
        ts = similarity(title, item.get("trackName") or "")
        if ts < 0.7:
            continue
        if artist and artist_similarity(artist, item.get("artistName") or "") < 0.55 and ts < 0.9:
            continue
        score = 0.6 * ts + 0.1
        if album and similarity(album, item.get("albumName") or "") > 0.8:
            score += 0.05
        if duration and item.get("duration") and abs(float(item["duration"]) - duration) <= 3:
            score += 0.1
        if item.get("syncedLyrics"):
            score += 0.05
        if score > best_score:
            best_score, best = score, text
    return best


# ================================================================ 调度：并发搜索 + 打分

SOURCE_FUNCS = {
    "qq": qq_search,
    "kugou": kugou_search,
    "netease": ne_search,
    "itunes": itunes_search,
    "musicbrainz": musicbrainz_search,
    "kuwo": kuwo_search,
    "deezer": deezer_search,
}
ID_TO_NAME = {
    "qq": "QQ音乐", "kugou": "酷狗音乐", "netease": "网易云音乐",
    "itunes": "iTunes", "musicbrainz": "MusicBrainz", "kuwo": "酷我音乐", "deezer": "Deezer",
}


def _title_match(want_title: str, cand_title: str) -> tuple[float, bool, bool]:
    """返回 (标题得分, 全名完全一致, 去括号版本后完全一致)。"""
    nw, nc = norm_text(want_title), norm_text(cand_title)
    cw, cc = norm_text(core_title(want_title)), norm_text(core_title(cand_title))
    exact = bool(nw) and nw == nc
    core_exact = bool(cw) and cw == cc
    title_score = max(similarity(want_title, cand_title),
                      similarity(core_title(want_title), core_title(cand_title)))
    if exact or core_exact:
        title_score = 1.0
    if has_alt_version(cand_title) and not has_alt_version(want_title):
        title_score -= 0.18
    return title_score, exact, core_exact


def score_candidate(track, cand: dict, want_title: str | None = None,
                    want_artist: str | None = None) -> float:
    """track 需要 search_title / search_artist / duration 属性（TrackInfo 或 dict）。

    规则：歌名（或去掉括号版本后的核心歌名）完全一致时，只要歌手不是完全不沾边就收；
    否则要求标题相似度 ≥0.70 且歌手相似度 ≥0.50。候选的匹配关键词存在 _match_title/_match_artist。
    """
    get = (lambda k: track.get(k, "")) if isinstance(track, dict) else (lambda k: getattr(track, k, ""))
    if want_title is None:
        want_title = cand.get("_match_title") or get("search_title") or get("title") or ""
    if want_artist is None:
        want_artist = cand["_match_artist"] if "_match_artist" in cand else (get("search_artist") or get("artist") or "")
    want_dur = float(get("duration") or 0.0)

    cand_title = cand.get("title") or ""
    cand_artist = cand.get("artist") or ""
    if not norm_text(want_title) or not norm_text(cand_title):
        return 0.0

    title_score, exact, core_exact = _title_match(want_title, cand_title)

    hints = []
    if not want_artist:
        raw_hints = get("artist_hints") or []
        if isinstance(raw_hints, (list, tuple)):
            hints = [h for h in raw_hints if h]
        elif isinstance(raw_hints, str) and raw_hints:
            hints = [raw_hints]
    if want_artist and cand_artist:
        artist_score = artist_similarity(want_artist, cand_artist)
    elif want_artist:
        artist_score = 0.45
    elif cand_artist and hints:
        # 纯歌名兜底轮：不能丢掉已知歌手约束，否则会被同名翻唱/同名不同歌带偏
        artist_score = max(artist_similarity(h, cand_artist) for h in hints)
        if artist_score < 0.25:
            return 0.0
    else:
        artist_score = 0.62

    same_title = exact or core_exact
    if same_title:
        if want_artist and cand_artist and artist_score < 0.25:
            return 0.0  # 同名但歌手完全对不上（很可能是翻唱/同名不同歌）
    else:
        if title_score < 0.70:
            return 0.0
        if (want_artist or hints) and artist_score < 0.50:
            return 0.0

    score = 0.55 * title_score + 0.35 * artist_score + SOURCE_PRIOR.get(cand.get("source") or "", 0.01)
    cand_dur = float(cand.get("duration") or 0.0)
    if want_dur and cand_dur:
        diff = abs(want_dur - cand_dur)
        if diff <= 3:
            score += 0.06
        elif diff <= 8:
            score += 0.02
        elif diff >= 45 and want_dur > 60:
            score -= 0.12
    return round(max(score, 0.01), 4)


_source_down_until: dict[str, float] = {}
_source_down_lock = threading.Lock()


def _source_available(sid: str) -> bool:
    with _source_down_lock:
        return time.time() >= _source_down_until.get(sid, 0.0)


def _mark_source_down(sid: str, exc: Exception, log=None) -> None:
    """某个平台连不上时，本次运行后续歌曲不再等它（避免每首歌都白等超时）。"""
    now = time.time()
    with _source_down_lock:
        already = now < _source_down_until.get(sid, 0.0)
        _source_down_until[sid] = now + 300.0
    if log and not already:
        log(f"  · {ID_TO_NAME.get(sid, sid)} 暂时不可用（{type(exc).__name__}），本次运行后续歌曲先跳过这个源")


def _run_batch(queries: list[tuple[str, str]], enabled_ids: list[str], timeout: float, log=None) -> list[dict]:
    """对每个 (歌名, 歌手) 关键词并发查询所有启用平台。"""
    tasks = []
    for title, artist in queries:
        for sid in enabled_ids:
            func = SOURCE_FUNCS.get(sid)
            if func is not None and _source_available(sid):
                tasks.append((sid, title, artist, func))
    if not tasks:
        return []
    raw: list[dict] = []
    with ThreadPoolExecutor(max_workers=min(12, len(tasks))) as pool:
        futures = {}
        for sid, title, artist, func in tasks:
            futures[pool.submit(func, title, artist, timeout)] = (sid, title, artist)
        for future in as_completed(futures):
            sid, title, artist = futures[future]
            try:
                items = future.result() or []
            except Exception as exc:  # noqa: BLE001
                _mark_source_down(sid, exc, log)
                items = []
            for cand in items:
                cand["_match_title"] = title
                cand["_match_artist"] = artist
            raw.extend(items)
    return raw


def _score_and_dedup(track, raw: list[dict]) -> list[dict]:
    scored = []
    for cand in raw:
        s = score_candidate(track, cand)
        if s > 0:
            cand["score"] = s
            scored.append(cand)
    dedup: dict[tuple, dict] = {}
    for cand in scored:
        key = (cand["source"], norm_text(cand.get("title") or ""), norm_text(cand.get("artist") or ""))
        old = dedup.get(key)
        if old is None or cand["score"] > old["score"]:
            dedup[key] = cand
    return sorted(dedup.values(), key=lambda c: c["score"], reverse=True)


def _good_enough(scored: list[dict]) -> bool:
    """第一轮结果是否已经足够可信（歌名一致且歌手基本对得上，得分较高）。"""
    if not scored:
        return False
    top = scored[0]
    title_score, exact, core_exact = _title_match(top.get("_match_title") or "", top.get("title") or "")
    return float(top.get("score") or 0) >= 0.76 and (exact or core_exact or title_score >= 0.85)


def search_all(track, enabled_ids: list[str], timeout: float, log=None) -> list[dict]:
    """多关键词、多平台并发搜索，返回通过匹配规则的候选（按分数降序）。

    第 1 轮：同时搜「文件名两种顺序（歌名-歌手 / 歌手-歌名）」和「去掉括号的核心歌名 + 歌手」，
            避免带 (Live) 等后缀时 QQ/网易云搜不到，也避免旧标签写错把搜索带偏。
    第 2 轮：第 1 轮没找到足够可信的结果时，再把其余拆法（已有标签、纯歌名等）并发补搜，
            纯歌名结果同样要用 artist_hints 校验歌手。
    """
    primary_title = getattr(track, "search_title", "") or getattr(track, "title", "")
    primary_artist = getattr(track, "search_artist", "") or getattr(track, "artist", "")
    if not primary_title:
        return []

    hypotheses: list[tuple[str, str]] = []
    round1: list[tuple[str, str]] = []

    def push(lst: list, t: str, a: str) -> None:
        t, a = (t or "").strip(), (a or "").strip()
        if t and (t, a) not in lst:
            lst.append((t, a))
        if t and (t, a) not in hypotheses:
            hypotheses.append((t, a))

    for q in getattr(track, "search_round1", None) or []:
        t, a = (q[0], q[1] if len(q) > 1 else "")
        push(round1, t, a)
    if not round1:
        push(round1, primary_title, primary_artist)
    round1 = round1[:3]
    for q in getattr(track, "search_queries", None) or []:
        t, a = (q[0], q[1] if len(q) > 1 else "")
        push(hypotheses, t, a)
    if not hypotheses:
        hypotheses.append(round1[0])
    if not any(a == "" for _t, a in hypotheses):
        hypotheses.append((primary_title, ""))

    raw = _run_batch(round1, enabled_ids, timeout, log)
    scored = _score_and_dedup(track, raw)
    if _good_enough(scored):
        return scored

    remaining = [q for q in hypotheses if q not in round1][:5]
    if remaining:
        words = " / ".join(f"{t} {a}".strip() for t, a in remaining)
        if log:
            log(f"  · 换关键词再搜：{words}")
        raw.extend(_run_batch(remaining, enabled_ids, timeout, log))
        scored = _score_and_dedup(track, raw)
    return scored


def fill_details(cand: dict, timeout: float) -> dict:
    """给搜索阶段只有索引的候选补全 专辑/年份/封面/流派 等。"""
    source = cand.get("source")
    ref = cand.get("lyric_ref") or {}
    if source == "网易云音乐" and ref.get("ne_id"):
        detail = ne_song_detail(int(ref["ne_id"]), timeout)
        for key in ("album", "year"):
            if not cand.get(key) and detail.get(key):
                cand[key] = detail[key]
        if detail.get("cover_urls") and not cand.get("cover_urls"):
            cand["cover_urls"] = detail["cover_urls"]
        for key in ("title", "artist", "duration"):
            if detail.get(key):
                cand[key] = detail[key]
    elif source == "酷狗音乐":
        if not cand.get("cover_urls"):
            try:
                cand["cover_urls"] = kugou_cover(cand, timeout)
            except Exception:  # noqa: BLE001
                pass
    elif source == "Deezer" and ref.get("deezer_album_id"):
        album = deezer_album(int(ref["deezer_album_id"]), timeout)
        for key, value in album.items():
            if value and not cand.get(key):
                cand[key] = value
    return cand


def pick_best(track, candidates: list[dict], timeout: float, log=None) -> tuple[dict | None, list[dict]]:
    if not candidates:
        return None, []
    top = candidates[:3]
    for cand in top:
        try:
            fill_details(cand, timeout)
        except Exception:  # noqa: BLE001
            pass
    for cand in top:
        rescored = score_candidate(track, cand)
        if rescored > 0:
            cand["score"] = rescored
    top.sort(key=lambda c: c["score"], reverse=True)
    return top[0], top[1:] + candidates[3:]


# ================================================================ 封面 / 歌词

def image_mime(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:2] == b"\xff\xd8":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:3] == b"GIF":
        return "image/gif"
    return ""


MIME_EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def download_cover(candidates: list[dict], timeout: float) -> tuple[bytes, str]:
    for cand in candidates:
        if not cand.get("cover_urls"):
            try:
                fill_details(cand, timeout)
            except Exception:  # noqa: BLE001
                pass
        for url in cand.get("cover_urls") or []:
            try:
                data = _http(url, headers={"Referer": "https://y.qq.com/"}, timeout=timeout)
            except Exception:  # noqa: BLE001
                continue
            if len(data) > 1024 and image_mime(data):
                return data, cand.get("source") or ""
    return b"", ""


def find_cover_fallback(track, winner: dict | None, timeout: float, log=None,
                        search_options: dict | None = None) -> tuple[bytes, str]:
    """封面兜底：按搜索条件（标题/原始文件名/艺术家/专辑）到 QQ / 网易云 / iTunes / 酷我 搜一圈，
    只挑歌名一致、时长接近的候选下载封面。"""
    from pathlib import Path as _P
    opts = search_options or {}
    base_title = (winner or {}).get("_match_title") or getattr(track, "search_title", "") or getattr(track, "title", "") or ""
    # 原始文件名解析出的歌名（用于“文件名”搜索条件）
    try:
        file_title = (getattr(track, "name", "") and _P(track.path).stem) or ""
        if " - " in file_title or "_" in file_title:
            from .textutil import parse_filename
            file_title = parse_filename(_P(track.path).stem)[0]
    except Exception:  # noqa: BLE001
        file_title = ""
    titles: list[str] = []
    def add_title(t: str) -> None:
        t = (t or "").strip()
        if t and t not in titles:
            titles.append(t)
    add_title(base_title)                     # 标题（必选）
    add_title(core_title(base_title))
    if opts.get("filename", False) and file_title:
        add_title(file_title)
        add_title(core_title(file_title))
    if not titles:
        return b"", ""
    artist = ((winner or {}).get("_match_artist") or getattr(track, "search_artist", "") or getattr(track, "artist", "") or "") if opts.get("artist", True) else ""
    album = (getattr(track, "album", "") or "") if opts.get("album", False) else ""
    query_artist = " ".join(x for x in (artist, album) if x).strip()
    queries: list[tuple[str, str]] = []
    for t in titles:
        if (t, query_artist) not in queries:
            queries.append((t, query_artist))
    queries = queries[:4]
    if not queries:
        return b"", ""

    funcs = [("qq", qq_search), ("netease", ne_search), ("itunes", itunes_search), ("kuwo", kuwo_search)]
    tasks = [(q, sid, fn) for q in queries for sid, fn in funcs if _source_available(sid)]
    if not tasks:
        return b"", ""
    if log:
        log("  · 主候选没封面，用「核心歌名 + 歌手」再兜底找封面：" + " / ".join(f"{t} {a}".strip() for t, a in queries))

    raw: list[dict] = []
    with ThreadPoolExecutor(max_workers=min(8, len(tasks))) as pool:
        futures = {pool.submit(fn, t, a, timeout): sid for (t, a), sid, fn in tasks}
        for fut in as_completed(futures):
            sid = futures[fut]
            try:
                items = fut.result() or []
            except Exception as exc:  # noqa: BLE001
                _mark_source_down(sid, exc, log)
                items = []
            for cand in items:
                cand["_fb_query"] = True
                raw.append(cand)

    want_dur = float(getattr(track, "duration", 0) or 0)
    hints = [h for h in (getattr(track, "artist_hints", None) or []) if h]
    if not hints:
        hint = getattr(track, "search_artist", "") or getattr(track, "artist", "")
        if hint:
            hints = [hint]
    want_cover_title = ct or base_title

    ranked: list[dict] = []
    for cand in raw:
        tscore, exact, core_exact = _title_match(want_cover_title, cand.get("title") or "")
        if not (exact or core_exact or tscore >= 0.78):
            continue
        dur = float(cand.get("duration") or 0.0)
        bonus = 0.0
        if want_dur and dur:
            diff = abs(want_dur - dur)
            if diff <= 3:
                bonus = 0.12
            elif diff <= 8:
                bonus = 0.06
            elif diff >= 45 and want_dur > 60:
                bonus = -0.25
        ascore = max([artist_similarity(h, cand.get("artist") or "") for h in hints] or [0.5])
        rank = 0.45 * (1.0 if (exact or core_exact) else tscore) + 0.25 * ascore + bonus
        cand["_fb_rank"] = round(rank, 4)
        ranked.append(cand)
    if not ranked:
        return b"", ""
    ranked.sort(key=lambda c: c["_fb_rank"], reverse=True)
    # 网易云等搜索结果不带封面 URL，先给前几个补详情再下载
    for cand in ranked[:4]:
        if not cand.get("cover_urls"):
            try:
                fill_details(cand, timeout)
            except Exception:  # noqa: BLE001
                pass
    ranked.sort(key=lambda c: c["_fb_rank"], reverse=True)
    return download_cover(ranked[:8], timeout)


def clean_lyric(text: str) -> str:
    if not text:
        return ""
    text = html.unescape(text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines).strip()


def lyric_valid(text: str) -> bool:
    if not text or len(text) < 8:
        return False
    for ln in text.split("\n"):
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^\[(ti|ar|al|by|offset|re|ve|length|kana|hash|sign|qq|total):", s, re.I):
            continue
        body = re.sub(r"\[\d{1,2}:\d{1,3}(?:[.:]\d{1,3})?\]", "", s).strip()
        if body:
            return True
    return False


_LRC_TS_HEAD_RE = re.compile(r"^\s*(?:\[\d{1,3}:\d{1,2}(?:[.:]\d{1,3})?\]\s*)+")


def extract_credits(text: str) -> dict:
    """从歌词头部/正文开头的制作信息行提取作词、作曲。

    兼容：QQ「词：方文山 / 曲：周杰伦」、网易云「[00:00.000] 作词 : xxx / 作曲 : xxx」、
    酷狗「作词：xxx / 作曲：xxx」、英文「Written by： / Lyrics by： / Composed by：」等。
    注意只匹配行首标签，不会把「编曲：」「制作人：」误写作曲。
    """
    out = {"lyricist": "", "composer": ""}
    if not text:
        return out

    def clean_val(value: str) -> str:
        value = html.unescape(value or "").strip()
        value = re.sub(r"\s{2,}", " ", value).strip(" -—|")
        return value[:160]

    def setv(role: str, value: str) -> None:
        cleaned = clean_val(value)
        if cleaned and not out[role]:
            out[role] = cleaned

    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")[:80]:
        line = _LRC_TS_HEAD_RE.sub("", raw).strip()
        line = re.sub(r"^\[[^\]]+\]\s*", "", line).strip()
        if not line or len(line) > 180:
            continue
        norm = line.replace("：", ":").strip()
        m = re.match(r"^(?:词曲|詞曲|作词作曲|作詞作曲|词/曲|詞/曲)\s*:?\s*(.+)$", norm)
        if m:
            setv("lyricist", m.group(1))
            setv("composer", m.group(1))
            continue
        m = re.match(r"^(?:作词|作詞|填词|填詞|词|詞)\s*:\s*(.+)$", norm)
        if m:
            setv("lyricist", m.group(1))
            continue
        m = re.match(r"^(?:作曲|谱曲|譜曲|曲)\s*:\s*(.+)$", norm)
        if m:
            setv("composer", m.group(1))
            continue
        m = re.match(r"^(?:written\s+by|songwriters?|writers?)\s*:?\s*(.+)$", norm, re.I)
        if m:
            setv("lyricist", m.group(1))
            setv("composer", m.group(1))
            continue
        m = re.match(r"^(?:lyrics?\s+by|lyricists?|words\s+by)\s*:?\s*(.+)$", norm, re.I)
        if m:
            setv("lyricist", m.group(1))
            continue
        m = re.match(r"^(?:composed\s+by|composers?|music\s+by)\s*:?\s*(.+)$", norm, re.I)
        if m:
            setv("composer", m.group(1))
            continue
    return out


def _script_profile(text: str) -> tuple[int, int]:
    """统计歌词正文（排除时间轴/制作信息）的汉字数与拉丁字母数。"""
    body_lines = []
    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        line = _LRC_TS_HEAD_RE.sub("", raw).strip()
        line = re.sub(r"^\[[^\]]+\]\s*", "", line).strip()
        if not line:
            continue
        if re.match(r"^(作词|作詞|作曲|编曲|編曲|词|詞|曲|lyrics?\s+by|composed\s+by|written\s+by)", line, re.I):
            continue
        body_lines.append(line)
    body = "\n".join(body_lines)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", body))
    latin = len(re.findall(r"[A-Za-z]", body))
    return cjk, latin


def _wants_english_original(winner: dict | None, track) -> bool:
    title = (winner or {}).get("title") or getattr(track, "search_title", "") or getattr(track, "title", "") or getattr(track, "name", "")
    artist = (winner or {}).get("artist") or getattr(track, "search_artist", "") or getattr(track, "artist", "") or ""
    text = f"{title} {artist}"
    return bool(re.search(r"[A-Za-z]", text)) and not re.search(r"[\u4e00-\u9fff]", text)


def _choose_original_translation(lyric: str, trans: str, want_english: bool) -> tuple[str, str]:
    """确保英文歌拿到的是英文原版；如果平台把原版和译文放反了，就交换。"""
    if not trans or not lyric:
        return lyric, trans
    lc, ll = _script_profile(lyric)
    tc, tl = _script_profile(trans)
    if want_english and lc > ll and tl > tc and (tc + tl) >= max(6, (lc + ll) // 4):
        return trans, lyric
    return lyric, trans


def _supplement_translation(title: str, artist: str, timeout: float,
                            ordered: list[dict], lyric_sources: dict) -> str:
    """原版歌词所在平台没有自带译文时，到已匹配候选 / 网易云 / QQ 官方歌词接口找平台自带译文。"""
    seen_qq: set[str] = set()
    seen_ne: set[int] = set()

    def from_candidate_refs() -> str:
        for cand in ordered[:8]:
            ref = cand.get("lyric_ref") or {}
            if ref.get("ne_id") and lyric_sources.get("netease", True):
                nid = int(ref["ne_id"])
                if nid in seen_ne:
                    continue
                seen_ne.add(nid)
                try:
                    _orig, trans = ne_lyric_bundle(nid, timeout)
                    trans = clean_lyric(trans)
                    if lyric_valid(trans):
                        return trans
                except Exception:  # noqa: BLE001
                    pass
            if ref.get("qq_mid") and lyric_sources.get("qq", True):
                mid = ref["qq_mid"]
                if mid in seen_qq:
                    continue
                seen_qq.add(mid)
                try:
                    _orig, trans = qq_lyric_bundle(mid, timeout)
                    trans = clean_lyric(trans)
                    if lyric_valid(trans):
                        return trans
                except Exception:  # noqa: BLE001
                    pass
        return ""

    found = from_candidate_refs()
    if found:
        return found

    titles = [title]
    ct = core_title(title)
    if ct and ct != title:
        titles.append(ct)
    for one_artist in _artist_search_variants(artist):
        for lt in titles:
            if lyric_sources.get("netease", True):
                try:
                    cands = ne_search(lt, one_artist, timeout) or []
                except Exception:  # noqa: BLE001
                    cands = []
                for cand in cands[:8]:
                    ts, exact, core_exact = _title_match(lt, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.80):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.25:
                        continue
                    ne_id = (cand.get("lyric_ref") or {}).get("ne_id")
                    if not ne_id or int(ne_id) in seen_ne:
                        continue
                    seen_ne.add(int(ne_id))
                    try:
                        _orig, trans = ne_lyric_bundle(int(ne_id), timeout)
                        trans = clean_lyric(trans)
                        if lyric_valid(trans):
                            return trans
                    except Exception:  # noqa: BLE001
                        continue
            if lyric_sources.get("qq", True):
                try:
                    cands = qq_search(lt, one_artist, timeout) or []
                except Exception:  # noqa: BLE001
                    cands = []
                for cand in cands:
                    ts, exact, core_exact = _title_match(lt, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.80):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.25:
                        continue
                    mid = (cand.get("lyric_ref") or {}).get("qq_mid")
                    if not mid or mid in seen_qq:
                        continue
                    seen_qq.add(mid)
                    try:
                        _orig, trans = qq_lyric_bundle(mid, timeout)
                        trans = clean_lyric(trans)
                        if lyric_valid(trans):
                            return trans
                    except Exception:  # noqa: BLE001
                        continue
    return ""


def fetch_lyric_bundle(track, winner: dict | None, accepted: list[dict], lyric_sources: dict,
                       timeout: float, log=None, want_translation: bool = True) -> tuple[str, str, str]:
    """返回 (歌词原版, 来源名, 平台自带译文)。原版绝不使用机器翻译；英文歌优先英文原版。"""
    title = (winner or {}).get("_match_title") or getattr(track, "search_title", "") or getattr(track, "title", "")
    if winner is not None and "_match_artist" in winner:
        artist = winner.get("_match_artist") or ""
    else:
        artist = getattr(track, "search_artist", "") or getattr(track, "artist", "")
    duration = float(getattr(track, "duration", 0) or 0)
    want_english = _wants_english_original(winner, track)

    ordered: list[dict] = []
    if winner:
        ordered.append(winner)
    ordered.extend(c for c in accepted if c is not winner)

    def finish(orig: str, trans: str, provider: str) -> tuple[str, str, str] | None:
        orig = clean_lyric(orig)
        if not lyric_valid(orig):
            return None
        original, translation = _choose_original_translation(orig, clean_lyric(trans), want_english)
        if not lyric_valid(translation) or translation == original:
            translation = ""
        if want_translation and want_english and not translation:
            extra = _supplement_translation(title, artist, timeout, [winner] + accepted if winner else accepted,
                                            lyric_sources)
            if extra and lyric_valid(extra) and extra != original:
                translation = extra
        if not want_translation:
            translation = ""
        return original, provider, translation

    seen_qq: set[str] = set()
    seen_ne: set[int] = set()
    kg_tried = False
    for cand in ordered:
        ref = cand.get("lyric_ref") or {}
        orig = trans = ""
        source_name = ""
        try:
            if ref.get("qq_mid") and lyric_sources.get("qq", True) and ref["qq_mid"] not in seen_qq:
                seen_qq.add(ref["qq_mid"])
                orig, trans = qq_lyric_bundle(ref["qq_mid"], timeout)
                source_name = "QQ音乐"
            elif ref.get("ne_id") and lyric_sources.get("netease", True) and int(ref["ne_id"]) not in seen_ne:
                seen_ne.add(int(ref["ne_id"]))
                orig, trans = ne_lyric_bundle(int(ref["ne_id"]), timeout)
                source_name = "网易云音乐"
            elif ref.get("kg_hash") and lyric_sources.get("kugou", True) and not kg_tried:
                kg_tried = True
                orig, trans = kugou_lyric(title, artist, duration, timeout), ""
                source_name = "酷狗音乐"
        except Exception as exc:  # noqa: BLE001
            if log:
                log(f"  · {cand.get('source')} 歌词失败: {type(exc).__name__}: {exc}")
        done = finish(orig, trans, source_name)
        if done:
            return done

    # 如果候选里没有酷狗的 ref，也单独试一次酷狗（按时长匹配）
    if lyric_sources.get("kugou", True) and not kg_tried:
        try:
            text = kugou_lyric(title, artist, duration, timeout)
            done = finish(text, "", "酷狗音乐")
            if done:
                return done
        except Exception:  # noqa: BLE001
            pass

    lyric_titles = [title]
    ct = core_title(title)
    if ct and ct != title:
        lyric_titles.append(ct)

    if lyric_sources.get("lrclib", True):
        for lt in lyric_titles:
            try:
                text = clean_lyric(lrclib_search_lyric(lt, artist, getattr(track, "album", ""), duration, timeout))
                done = finish(text, "", "LRCLIB")
                if done:
                    return done
            except Exception:  # noqa: BLE001
                continue

    # 最后兜底：直接用核心歌名 + 歌手简写到 QQ / 网易云 再搜一次并校验歌名+歌手后取歌词。
    artist_variants = _artist_search_variants(artist)
    for lt in lyric_titles:
        for one_artist in artist_variants:
            if lyric_sources.get("qq", True):
                try:
                    cands = qq_search(lt, one_artist, timeout) or []
                except Exception:  # noqa: BLE001
                    cands = []
                for cand in cands:
                    ts, exact, core_exact = _title_match(lt, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.80):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.25:
                        continue
                    mid = (cand.get("lyric_ref") or {}).get("qq_mid")
                    if not mid:
                        continue
                    try:
                        orig, trans = qq_lyric_bundle(mid, timeout)
                    except Exception:  # noqa: BLE001
                        continue
                    done = finish(orig, trans, "QQ音乐")
                    if done:
                        return done
            if lyric_sources.get("netease", True):
                try:
                    cands = ne_search(lt, one_artist, timeout) or []
                except Exception:  # noqa: BLE001
                    cands = []
                for cand in cands[:8]:
                    ts, exact, core_exact = _title_match(lt, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.80):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.25:
                        continue
                    ne_id = (cand.get("lyric_ref") or {}).get("ne_id")
                    if not ne_id:
                        continue
                    try:
                        orig, trans = ne_lyric_bundle(int(ne_id), timeout)
                    except Exception:  # noqa: BLE001
                        continue
                    done = finish(orig, trans, "网易云音乐")
                    if done:
                        return done
    return "", "", ""


def fetch_lyric(track, winner: dict | None, accepted: list[dict], lyric_sources: dict,
                timeout: float, log=None) -> tuple[str, str]:
    """兼容旧接口：返回 (歌词原文, 来源名)。"""
    text, provider, _trans = fetch_lyric_bundle(track, winner, accepted, lyric_sources,
                                                timeout, log=log, want_translation=False)
    return text, provider


def enrich_credits(track, winner: dict | None, rest: list[dict] | None,
                   allowed_sources: set[str] | list[str] | None, timeout: float, log=None) -> dict:
    """补齐作词/作曲：歌词头部（QQ / 网易云 / 酷狗）优先，最后用 MusicBrainz 作品关系兜底。"""
    out = {"lyricist": "", "composer": ""}
    cands = ([winner] if winner else []) + (rest or [])

    def merge(credits: dict) -> None:
        for key in ("lyricist", "composer"):
            value = (credits or {}).get(key) or ""
            if value and not out[key]:
                out[key] = value

    for cand in cands[:8]:
        merge({"lyricist": cand.get("lyricist") or "", "composer": cand.get("composer") or ""})
    if out["lyricist"] and out["composer"]:
        return out

    allow = set(allowed_sources) if allowed_sources is not None else {"qq", "netease", "kugou", "musicbrainz"}
    title = (winner or {}).get("_match_title") or getattr(track, "search_title", "") or getattr(track, "title", "") or ""
    if winner is not None and "_match_artist" in winner:
        artist = winner.get("_match_artist") or ""
    else:
        artist = getattr(track, "search_artist", "") or getattr(track, "artist", "") or ""
    duration = float(getattr(track, "duration", 0) or 0)

    def apply_text(text: str) -> None:
        if text and lyric_valid(text):
            merge(extract_credits(text))

    # 1) 已匹配候选对应的歌词引用（缓存命中时几乎不耗时间）
    for cand in cands[:8]:
        if out["lyricist"] and out["composer"]:
            return out
        ref = cand.get("lyric_ref") or {}
        if ref.get("qq_mid") and "qq" in allow:
            try:
                orig, trans = qq_lyric_bundle(ref["qq_mid"], timeout)
                apply_text(orig)
                apply_text(trans)
            except Exception:  # noqa: BLE001
                pass
        if ref.get("ne_id") and "netease" in allow:
            try:
                orig, trans = ne_lyric_bundle(int(ref["ne_id"]), timeout)
                apply_text(orig)
                apply_text(trans)
            except Exception:  # noqa: BLE001
                pass
        if ref.get("mbid") and "musicbrainz" in allow:
            merge(musicbrainz_work_credits(ref["mbid"], timeout))
    if out["lyricist"] and out["composer"]:
        return out

    # 2) 用「核心歌名 + 歌手」到 QQ / 网易云 / 酷狗再搜一轮，读取歌词头部制作信息
    titles: list[str] = []
    for t in (title, core_title(title)):
        t = (t or "").strip()
        if t and t not in titles:
            titles.append(t)
    artists = _artist_search_variants(artist) or [""]
    for t in titles[:2]:
        for a in artists[:2]:
            if out["lyricist"] and out["composer"]:
                return out
            if "qq" in allow and _source_available("qq"):
                try:
                    cs = qq_search(t, a, timeout) or []
                except Exception:  # noqa: BLE001
                    cs = []
                for cand in cs[:4]:
                    ts, exact, core_exact = _title_match(t, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.85):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.30:
                        continue
                    mid = (cand.get("lyric_ref") or {}).get("qq_mid")
                    if not mid:
                        continue
                    try:
                        orig, trans = qq_lyric_bundle(mid, timeout)
                        apply_text(orig)
                        apply_text(trans)
                    except Exception:  # noqa: BLE001
                        pass
                    if out["lyricist"] and out["composer"]:
                        return out
            if "netease" in allow and _source_available("netease"):
                try:
                    cs = ne_search(t, a, timeout) or []
                except Exception:  # noqa: BLE001
                    cs = []
                for cand in cs[:10]:
                    ts, exact, core_exact = _title_match(t, cand.get("title") or "")
                    if not (exact or core_exact or ts >= 0.85):
                        continue
                    if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.30:
                        continue
                    ne_id = (cand.get("lyric_ref") or {}).get("ne_id")
                    if not ne_id:
                        continue
                    try:
                        orig, trans = ne_lyric_bundle(int(ne_id), timeout)
                        apply_text(orig)
                        apply_text(trans)
                    except Exception:  # noqa: BLE001
                        pass
                    if out["lyricist"] and out["composer"]:
                        return out
            if ("kugou" in allow and duration and t == titles[0] and a == artists[0]
                    and _source_available("kugou")):
                try:
                    apply_text(kugou_lyric(title, artist, duration, timeout))
                except Exception:  # noqa: BLE001
                    pass

    # 3) MusicBrainz 作品关系兜底（英文歌/外文歌尤其有用）
    if (not out["lyricist"] or not out["composer"]) and "musicbrainz" in allow:
        mbids: list[str] = []
        for cand in cands[:8]:
            mbid = (cand.get("lyric_ref") or {}).get("mbid")
            if mbid and mbid not in mbids:
                mbids.append(mbid)
        if not mbids:
            try:
                cs = musicbrainz_search(title, artist, timeout) or []
            except Exception:  # noqa: BLE001
                cs = []
            for cand in cs[:3]:
                ts, exact, core_exact = _title_match(title, cand.get("title") or "")
                if not (exact or core_exact or ts >= 0.80):
                    continue
                if artist and cand.get("artist") and artist_similarity(artist, cand.get("artist") or "") < 0.30:
                    continue
                mbid = (cand.get("lyric_ref") or {}).get("mbid")
                if mbid:
                    mbids.append(mbid)
                    break
        if mbids:
            merge(musicbrainz_work_credits(mbids[0], timeout))
            if log and (out["lyricist"] or out["composer"]):
                log("  · MusicBrainz 补充了作词/作曲信息")
    return out