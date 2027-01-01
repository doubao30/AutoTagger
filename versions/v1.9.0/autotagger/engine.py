# -*- coding: utf-8 -*-
"""元数据引擎：搜索 → 打分 → 合并 → 封面 → 歌词 → 写入标签 → 重命名/整理。"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path

from . import cover as covermod
from . import lyrics as lyricmod
from . import sources, tagwriter
from .models import Settings, TrackInfo
from .textutil import (
    format_duration, format_track_filename, normalize_artist_separator,
    safe_filename,
)

TAG_KEYS = [
    "title", "artist", "album", "album_artist", "year", "track", "track_total",
    "disc", "disc_total", "genre", "composer", "lyricist", "copyright", "comment",
]


def _base_result(track: TrackInfo) -> dict:
    return {
        "path": track.path, "name": track.name, "ok": False, "matched": False,
        "status": "未匹配", "message": "", "source": "", "score": 0.0,
        "meta": {}, "cover": False, "cover_path": "", "lyric": False,
        "cover_kb": 0, "cover_dims": "", "cover_from": "",
        "lyric_source": "", "lyric_path": "", "lyric_skipped": False,
        "tags_written": False, "tags_error": "", "fields_written": [],
        "elapsed": 0.0, "duration": track.duration, "fmt": track.fmt,
        "bitrate": track.bitrate, "sample_rate": track.sample_rate,
        "channels": track.channels, "bits": track.bits, "size": track.size,
        "cover_bytes": b"", "lyric_preview": "", "existing": track.existing_fields(),
        "search_title": track.search_title, "search_artist": track.search_artist,
        "renamed_from": "", "renamed_to": "", "extracted_cover_path": "",
    }


def normalize_meta(meta: dict, settings: Settings) -> dict:
    """统一多艺术家连接符等展示/写入格式。"""
    out = dict(meta)
    for key in ("artist", "album_artist"):
        if out.get(key):
            out[key] = normalize_artist_separator(str(out[key]), settings.artist_separator)
    return out


def merge_metadata(winner: dict, rest: list[dict], track: TrackInfo, settings: Settings) -> dict:
    """winner 为主，其它高分候选只补空字段；fill_missing_only 时已有非空标签优先。"""
    meta = {k: (winner.get(k) or "") for k in TAG_KEYS}
    for alt in rest:
        if float(alt.get("score") or 0) < 0.55:
            continue
        for k in TAG_KEYS:
            if not meta.get(k) and alt.get(k):
                meta[k] = alt[k]
    existing = track.existing_fields()
    if settings.fill_missing_only:
        for k in TAG_KEYS:
            if existing.get(k):
                meta[k] = existing[k]
    return normalize_meta(meta, settings)


def cover_search_options(settings: Settings) -> dict:
    return {
        "filename": bool(settings.cover_search_filename),
        "artist": bool(settings.cover_search_artist),
        "album": bool(settings.cover_search_album),
    }


def _same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(str(a.resolve())) == os.path.normcase(str(b.resolve()))
    except OSError:
        return os.path.normcase(str(a)) == os.path.normcase(str(b))


def _is_under(path: Path, root: Path) -> bool:
    try:
        p = path.resolve()
        r = root.resolve()
        return p == r or r in p.parents
    except OSError:
        return False


def music_root_for(track_path: str, settings: Settings) -> Path:
    """歌曲所属的音乐根目录：优先匹配包含该文件的工作目录，否则用歌曲所在目录。"""
    p = Path(track_path)
    roots: list[Path] = []
    for d in [*(settings.active_dirs or []), *(settings.work_dirs or []), settings.last_work_dir]:
        if not d:
            continue
        rp = Path(d)
        try:
            if rp.is_dir() and _is_under(p, rp):
                roots.append(rp.resolve())
        except OSError:
            continue
    if roots:
        return max(roots, key=lambda x: len(x.parts))
    try:
        return p.resolve().parent
    except OSError:
        return p.parent


def _organize_folder(meta: dict, mode: str) -> str:
    if mode == "album":
        return safe_filename(meta.get("album") or "未知专辑", "未知专辑")
    raw = (meta.get("album_artist") or meta.get("artist") or "未知歌手").strip()
    parts = [x.strip() for x in re.split(r"\s*[/／、;；&＆]\s*", raw) if x.strip()]
    name = parts[0] if parts else raw
    return safe_filename(name or "未知歌手", "未知歌手")


def planned_audio_path(track_path: str, meta: dict, settings: Settings) -> Path:
    """按“重命名 + 歌曲整理”规则计算目标音频路径（不创建文件夹、不移动文件）。"""
    old_path = Path(track_path)
    target_dir = old_path.parent
    if settings.organize_songs in ("artist", "album"):
        target_dir = music_root_for(track_path, settings) / _organize_folder(meta, settings.organize_songs)
    stem = old_path.stem
    if settings.rename_enabled and (meta.get("title") or meta.get("artist")):
        stem = format_track_filename(meta, settings.rename_format, old_path.stem)
    target = target_dir / (stem + old_path.suffix)
    if _same_path(target, old_path):
        return old_path
    base_stem = stem
    n = 2
    while target.exists():
        target = target_dir / f"{base_stem} ({n}){old_path.suffix}"
        n += 1
    return target


def _sidecar_images(old_path: Path, new_path: Path, log=None) -> None:
    """音频改名/移动后，同步移动音频旁边的同名图片（picture 文件夹另行处理）。"""
    if _same_path(old_path, new_path):
        return
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        src = old_path.with_suffix(ext)
        dst = new_path.with_suffix(ext)
        if src.exists() and not _same_path(src, dst) and not dst.exists():
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
            except OSError as exc:
                if log:
                    log(f"  ! 同名文件移动失败 {src.name}: {exc}")


def move_audio_file(path: str, meta: dict, settings: Settings, log=None) -> tuple[str, str]:
    """按设置重命名/整理音频文件（可能跨文件夹移动），返回 (新路径, 旧路径)。"""
    old_path = Path(path)
    if not old_path.exists():
        return path, ""
    target = planned_audio_path(path, meta, settings)
    if _same_path(target, old_path):
        return path, ""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_path), str(target))
    except OSError as exc:
        if log:
            log(f"  ! 重命名/整理失败: {type(exc).__name__}: {exc}")
        return path, ""
    _sidecar_images(old_path, target, log=log)
    if log:
        if not _same_path(old_path.parent, target.parent):
            log(f"  √ 已整理：{old_path.name} → {target.parent.name}/{target.name}")
        else:
            log(f"  √ 已重命名：{old_path.name} → {target.name}")
    return str(target), str(old_path)


# 兼容旧调用名
def rename_track_file(path: str, meta: dict, settings: Settings, log=None) -> tuple[str, str]:
    return move_audio_file(path, meta, settings, log=log)


def lyric_file_format(settings: Settings) -> str:
    """返回歌词文件格式：lrc / lrc_txt / txt。"""
    fmt = getattr(settings, "lyric_file_format", "lrc")
    return fmt if fmt in ("lrc", "lrc_txt", "txt") else "lrc"


def lyric_target_path(track_path: str, meta: dict, settings: Settings, ext: str = ".lrc") -> Path:
    """歌词文件的保存路径：始终直接保存在歌曲所在文件夹，文件名与歌曲相同（不另建文件夹）。

    例如：桌面上的《青花瓷.flac》→ 桌面上的《青花瓷.lrc》。
    """
    return Path(track_path).with_suffix(ext)


def lyric_primary_path(track_path: str, meta: dict, settings: Settings) -> Path:
    """当前歌词文件格式对应的主文件路径（txt 格式返回 .txt，其余返回 .lrc）。"""
    ext = ".txt" if lyric_file_format(settings) == "txt" else ".lrc"
    return lyric_target_path(track_path, meta, settings, ext)


def write_lyric_files(track_path: str, meta: dict, settings: Settings, lyric_text: str,
                      allow_overwrite: bool = True) -> str:
    """按“歌词文件格式”把歌词写到歌曲所在文件夹，返回主文件路径（未写出为空字符串）。

    - lrc：只写同名 .lrc
    - lrc_txt：同时写同名 .lrc 与去时间轴的 .txt
    - txt：只写去时间轴的 .txt
    """
    if not lyric_text:
        return ""
    fmt = lyric_file_format(settings)
    p = Path(track_path)
    lrc = p.with_suffix(".lrc")
    txt = p.with_suffix(".txt")
    body = lyric_text if lyric_text.endswith("\n") else lyric_text + "\n"
    wrote: list[Path] = []
    if fmt in ("lrc", "lrc_txt"):
        if allow_overwrite or not lrc.exists() or lrc.stat().st_size == 0:
            lrc.write_bytes(lyricmod.encode_lyric(body, settings.lyric_encoding))
        if lrc.exists():
            wrote.append(lrc)
    if fmt in ("lrc_txt", "txt"):
        plain = lyricmod.to_plain_text(lyric_text)
        if plain:
            if allow_overwrite or not txt.exists() or txt.stat().st_size == 0:
                txt.write_bytes(lyricmod.encode_lyric(plain + "\n", settings.lyric_encoding))
            if txt.exists():
                wrote.append(txt)
    if not wrote:
        return ""
    return str(lrc if fmt in ("lrc", "lrc_txt") else txt)


def find_existing_lrc(track_path: str, settings: Settings) -> Path | None:
    """查找歌曲现有的歌词文件：优先歌曲旁的同名文件，兼容旧版 lyrics 文件夹。"""
    p = Path(track_path)
    fmt = lyric_file_format(settings)
    cands: list[Path] = []
    if fmt == "txt":
        cands.extend([p.with_suffix(".txt"), p.with_suffix(".lrc")])
    else:
        cands.append(p.with_suffix(".lrc"))
    root = music_root_for(track_path, settings)
    for ext in ((".lrc", ".txt") if fmt == "txt" else (".lrc",)):
        cands.extend([
            p.parent / "lyrics" / (p.stem + ext),
            root / "lyrics" / (p.stem + ext),
        ])
    seen: set[str] = set()
    for c in cands:
        key = os.path.normcase(str(c))
        if key in seen:
            continue
        seen.add(key)
        try:
            if c.exists() and c.is_file() and c.stat().st_size > 0:
                return c
        except OSError:
            continue
    return None


def picture_dir_for(track_path: str, settings: Settings | None = None) -> Path:
    """封面文件夹：整理歌曲时放在音乐根目录（与歌手/专辑文件夹并列）；默认与歌曲目录同级下的 picture。"""
    p = Path(track_path)
    if settings is not None and settings.organize_songs in ("artist", "album"):
        return music_root_for(track_path, settings) / "picture"
    return p.parent / "picture"


def write_cover_picture(track_path: str, stem: str, data: bytes, settings: Settings,
                        force: bool = False, log=None) -> str:
    """把封面写入 picture 文件夹（文件名与歌曲原名一致）；返回路径（失败为空）。"""
    if not data:
        return ""
    if not (force or settings.export_cover_file):
        return ""
    try:
        pic_dir = picture_dir_for(track_path, settings)
        pic_dir.mkdir(parents=True, exist_ok=True)
        target = pic_dir / (stem + tagwriter.cover_extension(data))
        if force or settings.overwrite_cover_file or not target.exists():
            target.write_bytes(data)
        return str(target)
    except OSError as exc:
        if log:
            log(f"  ! 封面图片保存失败: {exc}")
        return ""


def _move_old_cover(old_path: Path, new_path: Path, settings: Settings, log=None) -> str:
    """音频改名/移动后，把旧的 picture/旧歌名.jpg 同步到新的 picture 文件夹/新歌名.jpg。"""
    if _same_path(old_path, new_path):
        return ""
    new_dir = picture_dir_for(str(new_path), settings)
    src_dirs: list[Path] = []
    for d in (old_path.parent / "picture",
              music_root_for(str(old_path), settings) / "picture"):
        if all(not _same_path(d, x) for x in src_dirs):
            src_dirs.append(d)
    exts = (".jpg", ".jpeg", ".png", ".webp", ".gif")
    for d in src_dirs:
        for ext in exts:
            src = d / (old_path.stem + ext)
            if not src.exists():
                continue
            dst = new_dir / (new_path.stem + ext)
            if _same_path(src, dst):
                return str(dst)
            if dst.exists() and not settings.overwrite_cover_file:
                return str(dst)
            try:
                new_dir.mkdir(parents=True, exist_ok=True)
                if dst.exists():
                    dst.unlink()
                shutil.move(str(src), str(dst))
                if log:
                    log(f"  √ 封面已随歌曲移动：{dst.parent.name}/{dst.name}")
                return str(dst)
            except OSError as exc:
                if log:
                    log(f"  ! 旧封面移动失败 {src.name}: {exc}")
    return ""


def finalize_track_files(path: str, meta: dict, settings: Settings, cover_bytes: bytes = b"",
                         lyric_text: str = "", source_lrc_path: str | None = None,
                         write_lyric: bool = False, allow_overwrite_lyric: bool = True,
                         log=None) -> dict:
    """统一收尾：按设置重命名/整理音频，把 LRC 跟着音频移动并写入，保存 picture 封面。

    返回 {path, name, renamed_from, renamed_to, lyric_path, cover_path}。
    """
    old_audio = Path(path)
    old_lrc = Path(source_lrc_path) if source_lrc_path else None
    if old_lrc is None:
        old_lrc = find_existing_lrc(path, settings)
    out = {
        "path": str(old_audio), "name": old_audio.name,
        "renamed_from": "", "renamed_to": "",
        "lyric_path": "", "cover_path": "",
    }
    current = old_audio
    if old_audio.exists() and (settings.rename_enabled or settings.organize_songs != "none"):
        new_path_str, old_path_str = move_audio_file(str(old_audio), meta, settings, log=log)
        if old_path_str:
            out["renamed_from"] = old_path_str
            out["renamed_to"] = new_path_str
            current = Path(new_path_str)
    final_audio = current
    out["path"] = str(final_audio)
    out["name"] = final_audio.name

    # ---------- 歌词：跟随歌曲移动，并始终直接写到歌曲所在文件夹（同名） ----------
    if old_lrc is not None and old_lrc.exists():
        move_pairs = [(old_lrc, final_audio.with_suffix(old_lrc.suffix))]
        if old_lrc.suffix.lower() == ".lrc":
            old_txt = old_lrc.with_suffix(".txt")
            if old_txt.exists():
                move_pairs.append((old_txt, final_audio.with_suffix(".txt")))
        for src, dst in move_pairs:
            if _same_path(src, dst):
                continue
            try:
                if allow_overwrite_lyric or not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if dst.exists():
                        dst.unlink()
                    shutil.move(str(src), str(dst))
                    if log:
                        log(f"  √ 歌词已随歌曲移动：{dst.name}")
            except OSError as exc:
                if log:
                    log(f"  ! 歌词移动失败 {src.name}: {exc}")
    if write_lyric and lyric_text:
        try:
            written = write_lyric_files(
                str(final_audio), meta, settings, lyric_text,
                allow_overwrite=allow_overwrite_lyric,
            )
            if written:
                out["lyric_path"] = written
        except Exception as exc:  # noqa: BLE001
            if log:
                log(f"  ! 歌词保存失败: {type(exc).__name__}: {exc}")
    if not out["lyric_path"]:
        for cand in (lyric_primary_path(str(final_audio), meta, settings),
                     final_audio.with_suffix(".lrc"), final_audio.with_suffix(".txt")):
            try:
                if cand.exists() and cand.stat().st_size > 0:
                    out["lyric_path"] = str(cand)
                    break
            except OSError:
                continue

    # ---------- picture 封面 ----------
    moved_cover = _move_old_cover(old_audio, final_audio, settings, log=log)
    cpath = ""
    if cover_bytes and settings.export_cover_file:
        cpath = write_cover_picture(str(final_audio), final_audio.stem, cover_bytes, settings, log=log)
    if not cpath:
        cpath = moved_cover
    if cpath:
        out["cover_path"] = cpath
    return out


def _cover_result_fields(result: dict, cover_bytes: bytes, cw: int, ch: int, cover_from: str) -> None:
    result["cover"] = True
    result["cover_bytes"] = cover_bytes
    result["cover_kb"] = max(1, int(round(len(cover_bytes) / 1024.0)))
    result["cover_dims"] = f"{cw}×{ch}" if cw and ch else ""
    result["cover_from"] = cover_from or ""


def _fetch_and_process_cover(track, winner, rest, settings, emit) -> tuple[bytes, str, int, int, str]:
    candidates = ([winner] if winner else []) + list(rest or [])
    data, src = sources.download_cover(candidates[:5], settings.source_timeout)
    if not data:
        try:
            data, src = sources.find_cover_fallback(
                track, winner, settings.source_timeout, log=emit,
                search_options=cover_search_options(settings))
        except Exception as exc:  # noqa: BLE001
            emit(f"  ! 兜底封面搜索失败: {type(exc).__name__}: {exc}")
    if not data:
        return b"", "", 0, 0, ""
    try:
        data, cw, ch = covermod.process_cover(
            data, settings.cover_resolution, settings.cover_max_kb, settings.cover_format)
    except Exception as exc:  # noqa: BLE001
        cw = ch = 0
        emit(f"  ! 封面压缩失败，使用原图: {type(exc).__name__}: {exc}")
    return data, src, cw, ch, src


def process_track(track: TrackInfo, settings: Settings, log=None) -> dict:
    """完整流程：匹配元数据 + 封面 + 歌词 + 写入标签 + 重命名/歌曲整理 + 歌词/封面另存。"""
    started = time.time()
    result = _base_result(track)
    old_path = Path(track.path)

    def emit(msg: str) -> None:
        if log:
            log(msg)

    emit(f"[*] {track.name} → 搜索「{track.search_title} {track.search_artist}」".rstrip())
    enabled = settings.enabled_meta_sources()
    if not enabled:
        result["message"] = "没有启用任何数据源"
        result["status"] = "失败"
        emit("  × 没有启用任何元数据源，请到设置里勾选")
        return result

    candidates = sources.search_all(track, enabled, settings.source_timeout, log=emit)
    winner, rest = sources.pick_best(track, candidates, settings.source_timeout, log=emit)

    if winner is None:
        result["message"] = "所有平台都没有匹配到"
        emit("  × 没有平台匹配到这首歌（可试试调整数据源或文件名）")
    else:
        meta = merge_metadata(winner, rest, track, settings)
        result["matched"] = True
        result["meta"] = meta
        result["source"] = winner.get("source") or ""
        result["score"] = float(winner.get("score") or 0)
        emit(f"  √ {meta.get('title')} / {meta.get('artist')} / 《{meta.get('album')}》 {meta.get('year')} "
             f"· {winner.get('source')}（{winner.get('score')}）")

        # ---------- 封面 ----------
        cover_bytes = b""
        if settings.embed_cover or settings.export_cover_file:
            cover_bytes, cover_from, cw, ch, _ = _fetch_and_process_cover(track, winner, rest, settings, emit)
            if cover_bytes:
                _cover_result_fields(result, cover_bytes, cw, ch, cover_from)
                size_text = (result["cover_dims"] + " · " if result["cover_dims"] else "") + f"{result['cover_kb']} KB"
                emit(f"  √ 封面 {size_text}（上限 {settings.cover_max_kb} KB，{cover_from}）")
            else:
                emit("  × 没有找到封面")

        # ---------- 歌词（先抓到内存，重命名/整理后再写入磁盘） ----------
        raw_lyric = ""
        rendered = ""
        lyric_provider = ""
        trans_lyric = ""
        allow_overwrite_lyric = bool(settings.overwrite_lyrics_file and settings.lyric_overwrite)
        existing_lrc_path = find_existing_lrc(str(old_path), settings)
        existing_lyric_text = ""
        if existing_lrc_path is not None:
            try:
                existing_lyric_text = lyricmod.read_lyric_file(str(existing_lrc_path))
            except Exception:  # noqa: BLE001
                existing_lyric_text = ""
        lyric_skipped = False
        if settings.lyrics_enabled:
            if existing_lrc_path is not None and not allow_overwrite_lyric:
                lyric_skipped = True
                emit(f"  · 歌词已存在，跳过: {existing_lrc_path.name}")
            else:
                try:
                    raw_lyric, lyric_provider, trans_lyric = sources.fetch_lyric_bundle(
                        track, winner, rest, settings.lyric_sources, settings.source_timeout,
                        log=emit, want_translation=(settings.lyric_layout != "original_only"))
                    if raw_lyric:
                        rendered = lyricmod.render_lyric(raw_lyric, settings, translation=trans_lyric, log=emit)
                except Exception as exc:  # noqa: BLE001
                    emit(f"  × 歌词处理失败: {type(exc).__name__}: {exc}")

        # ---------- 作词 / 作曲 ----------
        try:
            credits = sources.extract_credits(raw_lyric or existing_lyric_text) if (raw_lyric or existing_lyric_text) else {}
            for key in ("lyricist", "composer"):
                value = credits.get(key)
                if value and (not meta.get(key) or not settings.fill_missing_only):
                    meta[key] = value
            if not meta.get("lyricist") or not meta.get("composer"):
                extra_credits = sources.enrich_credits(
                    track, winner, rest, set(enabled), settings.source_timeout, log=emit)
                for key in ("lyricist", "composer"):
                    value = extra_credits.get(key)
                    if value and not meta.get(key):
                        meta[key] = value
            meta = normalize_meta(meta, settings)
            result["meta"] = meta
            if meta.get("lyricist") or meta.get("composer"):
                bits = []
                if meta.get("lyricist"):
                    bits.append("作词：" + meta["lyricist"])
                if meta.get("composer"):
                    bits.append("作曲：" + meta["composer"])
                emit("  √ " + " · ".join(bits))
        except Exception as exc:  # noqa: BLE001
            emit(f"  ! 作词/作曲补齐失败: {type(exc).__name__}: {exc}")

        # 准备最终歌词文本（新抓的优先；没有新歌词则保留/修复旧歌词）
        repaired_existing = (lyricmod.repair_legacy_bilingual(existing_lyric_text, settings, log=emit)
                             if existing_lyric_text else "")
        repair_changed = bool(repaired_existing and existing_lyric_text and
                              repaired_existing.strip() != existing_lyric_text.strip())
        lyric_preview_text = rendered or repaired_existing or existing_lyric_text
        embed_lyrics_text = ""
        if settings.lyrics_enabled and lyric_preview_text:
            embed_lyrics_text = lyric_preview_text.replace("{\\fs14}", "")
            meta["lyrics"] = embed_lyrics_text
        result["meta"] = meta
        if repair_changed and existing_lrc_path is not None:
            emit("  √ 已修复旧版同时间戳双行歌词（播放器只显示中文的问题）")

        # ---------- 写标签（先在旧路径上写，随后统一改名/整理） ----------
        if settings.write_tags:
            embed = cover_bytes if settings.embed_cover else b""
            try:
                written = tagwriter.write_tags(str(old_path), meta, embed, settings.id3_plan)
                result["tags_written"] = True
                result["fields_written"] = written
                emit(f"  √ 元数据已写入（{len(written)} 项，{track.fmt}）")
            except Exception as exc:  # noqa: BLE001
                result["tags_error"] = f"{type(exc).__name__}: {exc}"
                emit(f"  ! 元数据写入失败: {result['tags_error']}")

        # ---------- 统一收尾：重命名/整理 + LRC 跟随歌曲 + picture 封面 ----------
        should_write_lrc = bool(settings.lyrics_enabled and lyric_preview_text)
        allow_write = allow_overwrite_lyric or repair_changed or (existing_lrc_path is None)
        fin = finalize_track_files(
            str(old_path), meta, settings,
            cover_bytes=cover_bytes if settings.export_cover_file else b"",
            lyric_text=lyric_preview_text if should_write_lrc else "",
            source_lrc_path=str(existing_lrc_path) if existing_lrc_path is not None else None,
            write_lyric=should_write_lrc,
            allow_overwrite_lyric=allow_write,
            log=emit,
        )
        if fin.get("renamed_from") and fin.get("renamed_to"):
            result["renamed_from"] = fin["renamed_from"]
            result["renamed_to"] = fin["renamed_to"]
        result["path"] = fin.get("path") or str(old_path)
        result["name"] = fin.get("name") or Path(result["path"]).name
        if fin.get("lyric_path"):
            result["lyric_path"] = fin["lyric_path"]
            result["lyric"] = True
        if cover_bytes and settings.export_cover_file and fin.get("cover_path"):
            result["cover_path"] = fin["cover_path"]
            cp = Path(fin["cover_path"])
            emit(f"  √ 封面已保存：{cp.parent.name}/{cp.name}")

        if settings.lyrics_enabled and lyric_preview_text:
            result["lyric"] = True
            result["lyric_skipped"] = lyric_skipped
            result["lyric_preview"] = lyric_preview_text
            if rendered:
                result["lyric_source"] = lyric_provider
                result["lyric_translated"] = bool(trans_lyric)
            if repair_changed:
                result["lyric_repaired"] = True
            if should_write_lrc and fin.get("lyric_path"):
                lp = Path(fin["lyric_path"])
                suffix = "，含平台自带译文" if trans_lyric else ""
                src_name = lyric_provider or "已有歌词"
                emit(f"  √ 歌词 {lp.name}（{src_name}，{len(lyric_preview_text)} 字{suffix}）")
            elif lyric_skipped:
                result["lyric_skipped"] = True
        elif settings.lyrics_enabled and not lyric_preview_text:
            emit("  × 没有找到可用歌词")

    # ---------- 状态判定 ----------
    result["elapsed"] = round(time.time() - started, 2)
    if result["matched"]:
        problems = []
        if settings.write_tags and not result["tags_written"]:
            problems.append("写标签失败")
        if settings.lyrics_enabled and not result["lyric"]:
            problems.append("无歌词")
        result["ok"] = not problems
        result["status"] = "完成" if not problems else ("部分完成" if result["tags_written"] else "失败")
        if problems and not result["message"]:
            result["message"] = "，".join(problems)
    else:
        result["ok"] = False
        result["status"] = "未匹配" if result["message"] != "没有启用任何数据源" else "失败"
    emit(f"  [{result['status']}] 用时 {result['elapsed']}s")
    return result


# ================================================================ 单项操作

def process_cover_only(track: TrackInfo, settings: Settings, log=None) -> dict:
    """只补封面：搜索并写入封面；按设置可同时保存到 picture/歌曲名。"""
    started = time.time()
    result = _base_result(track)

    def emit(msg: str) -> None:
        if log:
            log(msg)

    emit(f"[*] {track.name} → 仅匹配封面")
    enabled = settings.enabled_meta_sources()
    winner = rest = None
    rest_list: list[dict] = []
    if enabled:
        candidates = sources.search_all(track, enabled, settings.source_timeout, log=emit)
        winner, rest_list = sources.pick_best(track, candidates, settings.source_timeout, log=emit)
        rest = rest_list
    cover_bytes, cover_from, cw, ch, _ = _fetch_and_process_cover(track, winner, rest_list, settings, emit)
    if not cover_bytes:
        result["message"] = "没有找到封面"
        result["status"] = "未匹配"
        result["elapsed"] = round(time.time() - started, 2)
        emit("  × 没有找到封面")
        return result
    _cover_result_fields(result, cover_bytes, cw, ch, cover_from)
    if winner:
        result["matched"] = True
        result["source"] = winner.get("source") or ""
    result["meta"] = track.existing_fields() if not settings.fill_missing_only else {}
    # 只写封面：沿用音频原有字段，不覆盖普通标签
    if settings.embed_cover or settings.write_tags:
        try:
            base_meta = track.existing_fields()
            tagwriter.write_tags(track.path, base_meta, cover_bytes if settings.embed_cover else b"", settings.id3_plan)
            result["tags_written"] = True
            result["fields_written"] = ["cover"]
        except Exception as exc:  # noqa: BLE001
            result["tags_error"] = f"{type(exc).__name__}: {exc}"
            emit(f"  ! 封面写入失败: {result['tags_error']}")
    if settings.export_cover_file:
        cpath = write_cover_picture(track.path, Path(track.path).stem, cover_bytes, settings, log=emit)
        if cpath:
            result["cover_path"] = cpath
            emit(f"  √ 封面已保存：picture/{Path(cpath).name}")
    result["ok"] = bool(result["tags_written"] or result["cover_path"] or not settings.embed_cover)
    result["status"] = "完成" if result["ok"] else "失败"
    size_text = (result["cover_dims"] + " · " if result["cover_dims"] else "") + f"{result['cover_kb']} KB"
    emit(f"  √ 封面 {size_text}（{cover_from}）")
    result["elapsed"] = round(time.time() - started, 2)
    return result


def process_lyrics_only(track: TrackInfo, settings: Settings, log=None) -> dict:
    """只下载歌词并另存为同名 .lrc（不修改音频标签）。"""
    started = time.time()
    result = _base_result(track)

    def emit(msg: str) -> None:
        if log:
            log(msg)

    emit(f"[*] {track.name} → 仅下载歌词")
    candidates: list[dict] = []
    winner = None
    if settings.enabled_meta_sources():
        candidates = sources.search_all(track, settings.enabled_meta_sources(), settings.source_timeout, log=emit)
        winner, rest = sources.pick_best(track, candidates, settings.source_timeout, log=emit)
    else:
        rest = []
    meta = merge_metadata(winner, rest, track, settings) if winner else dict(track.existing_fields())
    if winner:
        result["matched"] = True
        result["source"] = winner.get("source") or ""
        result["meta"] = meta
    planned_lrc = lyric_primary_path(track.path, meta, settings)
    allow_overwrite = bool(settings.overwrite_lyrics_file and settings.lyric_overwrite)
    if planned_lrc.exists() and planned_lrc.stat().st_size > 0 and not allow_overwrite:
        try:
            existing_text = lyricmod.read_lyric_file(str(planned_lrc))
        except Exception:  # noqa: BLE001
            existing_text = ""
        result["lyric"] = True
        result["lyric_skipped"] = True
        result["lyric_path"] = str(planned_lrc)
        result["lyric_preview"] = existing_text
        result["ok"] = True
        result["status"] = "完成"
        result["message"] = "歌词已存在，未覆盖"
        result["elapsed"] = round(time.time() - started, 2)
        emit(f"  · 歌词已存在，未覆盖: {planned_lrc.name}")
        return result
    try:
        raw, provider, trans = sources.fetch_lyric_bundle(
            track, winner, rest if winner else [], settings.lyric_sources, settings.source_timeout,
            log=emit, want_translation=(settings.lyric_layout != "original_only"))
        if not raw:
            result["message"] = "没有找到可用歌词"
            result["status"] = "未匹配"
            result["elapsed"] = round(time.time() - started, 2)
            emit("  × 没有找到可用歌词")
            return result
        rendered = lyricmod.render_lyric(raw, settings, translation=trans, log=emit)
        if not rendered:
            result["message"] = "歌词内容为空"
            result["status"] = "未匹配"
            result["elapsed"] = round(time.time() - started, 2)
            return result
        lrc_path = planned_lrc
        lrc_path.parent.mkdir(parents=True, exist_ok=True)
        written = write_lyric_files(track.path, meta, settings, rendered, allow_overwrite=True)
        if not written:
            written = str(lrc_path)
        result["lyric"] = True
        result["lyric_source"] = provider
        result["lyric_path"] = written
        result["lyric_preview"] = rendered
        result["lyric_translated"] = bool(trans)
        result["ok"] = True
        result["status"] = "完成"
        emit(f"  √ 歌词 {lrc_path.name}（{provider}，{len(rendered)} 字）")
    except Exception as exc:  # noqa: BLE001
        result["message"] = f"{type(exc).__name__}: {exc}"
        result["status"] = "失败"
        emit(f"  × 歌词下载失败: {result['message']}")
    result["elapsed"] = round(time.time() - started, 2)
    return result


def extract_cover_to_file(track: TrackInfo, settings: Settings, extra_cover: bytes = b"", log=None) -> dict:
    """提取封面保存到 歌曲目录/picture/歌曲原名.扩展名（优先内嵌封面，其次已缓存封面/在线兜底）。"""
    started = time.time()
    result = _base_result(track)

    def emit(msg: str) -> None:
        if log:
            log(msg)

    emit(f"[*] {track.name} → 提取封面到 picture 文件夹")
    data = extra_cover or b""
    source = "缓存封面" if data else ""
    if not data:
        data = tagwriter.read_embedded_cover(track.path)
        source = "内嵌封面" if data else ""
    if not data:
        try:
            winner = rest = None
            rest_list: list[dict] = []
            if settings.enabled_meta_sources():
                cands = sources.search_all(track, settings.enabled_meta_sources(), settings.source_timeout, log=emit)
                winner, rest_list = sources.pick_best(track, cands, settings.source_timeout, log=emit)
            data, source, cw, ch, _ = _fetch_and_process_cover(track, winner, rest_list, settings, emit)
        except Exception as exc:  # noqa: BLE001
            emit(f"  ! 在线获取封面失败: {type(exc).__name__}: {exc}")
            data = b""
    if not data:
        result["message"] = "没有可提取的封面"
        result["status"] = "未匹配"
        result["elapsed"] = round(time.time() - started, 2)
        emit("  × 没有可提取的封面")
        return result
    try:
        processed, cw, ch = covermod.process_cover(
            data, settings.cover_resolution, settings.cover_max_kb, settings.cover_format)
        if processed:
            data = processed
    except Exception:  # noqa: BLE001
        pass
    target = picture_dir_for(track.path, settings) / (Path(track.path).stem + tagwriter.cover_extension(data))
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    except OSError as exc:
        result["message"] = f"封面保存失败: {exc}"
        result["status"] = "失败"
        result["elapsed"] = round(time.time() - started, 2)
        emit(f"  × {result['message']}")
        return result
    kb = max(1, int(round(len(data) / 1024.0)))
    result["ok"] = True
    result["status"] = "完成"
    result["matched"] = True
    result["cover"] = True
    result["cover_bytes"] = data
    result["cover_kb"] = kb
    result["cover_dims"] = f"{cw}×{ch}" if cw and ch else ""
    result["cover_path"] = str(target)
    result["extracted_cover_path"] = str(target)
    result["cover_from"] = source
    result["elapsed"] = round(time.time() - started, 2)
    emit(f"  √ 已提取封面：picture/{target.name}（{kb} KB，{source}）")
    return result


def scan_files(directories: list[str], recursive: bool = True) -> list[str]:
    files: list[str] = []
    seen: set[str] = set()
    for directory in directories:
        root = Path(directory)
        if not root.is_dir():
            continue
        iterator = root.rglob("*") if recursive else root.glob("*")
        for p in iterator:
            try:
                if not p.is_file() or p.suffix.lower() not in tagwriter.SUPPORTED_EXTS:
                    continue
                # 跳过 picture 文件夹里的图片/文件
                key = str(p.resolve()).lower()
                if key not in seen:
                    seen.add(key)
                    files.append(str(p))
            except OSError:
                continue
    return sorted(files)


def describe_track(track: TrackInfo) -> str:
    parts = [track.fmt or "?"]
    if track.duration:
        parts.append(format_duration(track.duration))
    if track.bitrate:
        parts.append(f"{track.bitrate // 1000} kbps")
    if track.sample_rate:
        parts.append(f"{track.sample_rate} Hz")
    if track.bits:
        parts.append(f"{track.bits} bit")
    return " · ".join(parts)