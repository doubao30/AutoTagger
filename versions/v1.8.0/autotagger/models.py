# -*- coding: utf-8 -*-
"""数据模型：设置、曲目信息、候选元数据、设置持久化。"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

APP_NAME = "ZeroAutoTagger"
APP_TITLE = "Zero Auto Tagger · 音乐元数据工坊"
APP_VERSION = "1.8.0"
AUTHOR_EMAIL = "z18126222832@iCloud.com"

# 平台 id → 展示名
SOURCE_NAMES = {
    "qq": "QQ音乐",
    "kugou": "酷狗音乐",
    "netease": "网易云音乐",
    "itunes": "iTunes / Apple Music",
    "musicbrainz": "MusicBrainz",
    "kuwo": "酷我音乐",
    "deezer": "Deezer（海外源）",
}
DEFAULT_SOURCE_ORDER = ["qq", "kugou", "netease", "itunes", "musicbrainz", "kuwo", "deezer"]
# 国内直连通常超时的源，默认关闭
DEFAULT_SOURCE_ENABLED = {
    "qq": True, "kugou": True, "netease": True, "itunes": True,
    "musicbrainz": True, "kuwo": True, "deezer": False,
}
LYRIC_SOURCE_NAMES = {
    "qq": "QQ音乐歌词", "netease": "网易云歌词", "kugou": "酷狗歌词", "lrclib": "LRCLIB 开放歌词库",
}
DEFAULT_LYRIC_ENABLED = {"qq": True, "netease": True, "kugou": True, "lrclib": True}
# 这些源不提供“歌词”能力时不会参与歌词抓取；歌词能力由 lyric_ref 决定

LAYOUT_OPTIONS = [
    ("original_only", "仅原文（不双语）"),
    ("translation_only", "仅译文"),
    ("en_left", "推荐 · 单行兼容：英文在前 · 中文在后"),
    ("zh_left", "单行兼容：中文在前 · 英文在后"),
    ("en_top", "双行：英文在上（大） · 中文在下（小）— 需播放器支持同时间戳双行"),
    ("zh_top", "双行：中文在上（大） · 英文在下（小）— 需播放器支持同时间戳双行"),
]
TRANSLATE_OPTIONS = [
    ("off", "关闭机器翻译（默认：保留原版 + 平台自带译文）"),
    ("mymemory", "英文歌词机器翻译成中文（MyMemory 免费接口）"),
    ("google", "英文歌词机器翻译成中文（Google 优先，失败自动回退 MyMemory）"),
]
ZH_CONVERT_OPTIONS = [
    ("none", "不转换"),
    ("t2s", "繁体 → 简体"),
    ("s2t", "简体 → 繁体"),
]
LYRIC_ENCODINGS = ["UTF-8", "UTF-16", "GBK", "GB18030", "GB2312", "Big5"]
ID3_PLANS = [
    ("v23_utf16", "ID3v2.3 UTF-16"),
    ("v24_utf8", "ID3v2.4 UTF-8"),
    ("v23_gbk", "ID3v2.3 + GBK（旧版配置兼容）"),
    ("v23_latin1", "ID3v2.3 + Latin-1（旧版配置兼容）"),
    ("v23_utf16_v1", "ID3v2.3(UTF-16) + ID3v1（旧版配置兼容）"),
    ("v1_gbk", "ID3v1 GBK（旧版配置兼容）"),
    ("v1_latin1", "ID3v1 Latin-1（旧版配置兼容）"),
]


@dataclass
class Settings:
    # ---- 界面语言 ----
    language: str = "zh_CN"  # zh_CN / zh_TW / en_US

    # ---- 工作目录 ----
    work_dirs: list[str] = field(default_factory=list)
    active_dirs: list[str] = field(default_factory=list)
    last_work_dir: str = ""
    recursive: bool = True

    # ---- 数据源 ----
    source_order: list[str] = field(default_factory=lambda: list(DEFAULT_SOURCE_ORDER))
    sources_enabled: dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_SOURCE_ENABLED))
    unified_source: str = "auto"  # auto=按优先级多源补齐；其它值=全部标签统一只用这个源

    # ---- 歌词 / LRC ----
    lyrics_enabled: bool = True
    lyric_sources: dict[str, bool] = field(default_factory=lambda: dict(DEFAULT_LYRIC_ENABLED))
    lyric_overwrite: bool = True
    lyric_export_txt: bool = False
    lyric_keep_headers: bool = True
    lyric_strip_metadata: bool = False
    lyric_normalize_time: str = "xx"  # keep / xx（三位毫秒转两位）/ xxx
    lyric_remove_timestamps: bool = True  # 删除时间标签，仅保留歌词文本
    lyric_remove_blank: bool = True
    lyric_zh_convert: str = "none"      # none / t2s / s2t
    lyric_translate: str = "off"        # off / mymemory / google（默认关闭，不机器翻译）
    lyric_layout: str = "en_left"       # 默认：单行兼容（英文在前 · 中文在后）；见 LAYOUT_OPTIONS
    lyric_layout_v2: bool = True        # 旧配置迁移标记：v1.1 及以前的默认 zh_top 自动升级为 en_top
    lyric_layout_v3: bool = True        # v1.2.1 迁移标记：旧双行布局自动改为单行兼容，避免播放器只剩最后一行（中文）
    lyric_small_font: bool = True
    lyric_sep: str = " ｜ "
    lyric_encoding: str = "UTF-8"
    save_lrc_with_tags: bool = True       # 保存文件标签时同时保存歌词 LRC
    export_lyrics_file: bool = True       # 默认把 LRC 歌词另存为文件（固定放在lyrics文件夹）
    overwrite_lyrics_file: bool = True    # 覆盖已存在的歌词文件
    lyric_save_mode: str = "same"          # same / custom（自定义歌词根目录；默认仍与歌曲目录体系一致）
    lyric_save_dir: str = ""               # 自定义歌词保存根目录
    lyric_filename_format: str = "same"    # same / artist_title / title_artist
    organize_songs: str = "none"           # 歌曲文件整理：none / artist / album

    # ---- 文件重命名 ----
    rename_enabled: bool = True
    rename_format: str = "{title} - {artist}"
    rename_presets: str = "title_artist"

    # ---- 标签与封面 ----
    write_tags: bool = True
    embed_cover: bool = True
    export_cover_file: bool = True   # 默认创建 picture 文件夹单独保存（同时内嵌到音频）
    overwrite_cover_file: bool = True
    fill_missing_only: bool = False  # 只补空字段，不覆盖已有非空标签
    cover_resolution: int = 2000    # 封面清晰度（最长边像素，最高 4000×4000）
    cover_max_kb: int = 2000        # 封面最大占用（KB，最高 10000KB）
    cover_format: str = "auto"      # auto / jpg
    cover_search_filename: bool = True
    cover_search_artist: bool = True
    cover_search_album: bool = True
    artist_separator: str = " / "    # 多艺术家连接符：/ 、 ;

    # ---- 编码方案（ID3）----
    id3_plan: str = "v23_utf16"

    # ---- 性能 ----
    source_timeout: int = 12
    max_workers: int = 6

    # ---- 杂项 ----
    settings_schema: int = 2          # 2 = v1.3.1 保存/整理默认值
    last_file_dir: str = ""
    window_geometry: str = ""

    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Settings":
        raw = data or {}
        known = {f.name for f in dataclasses.fields(cls)}
        clean = {}
        for key, value in raw.items():
            if key in known:
                clean[key] = value
        legacy_layout = "lyric_layout_v2" not in raw
        legacy_dual_line = "lyric_layout_v3" not in raw
        legacy_schema = int(raw.get("settings_schema") or 1) < 2
        obj = cls(**clean)
        if legacy_layout and obj.lyric_layout == "zh_top":
            obj.lyric_layout = "en_top"
        # v1.2.1：mpv.net 等播放器遇到同一时间戳的双行歌词时只保留最后一行（中文），
        # 导致英文原版被覆盖；旧配置自动迁移为单行兼容布局，双行布局仍可在设置里手动选择。
        if legacy_dual_line:
            if obj.lyric_layout == "en_top":
                obj.lyric_layout = "en_left"
            elif obj.lyric_layout == "zh_top":
                obj.lyric_layout = "zh_left"
        # v1.3.1：保存/整理默认值按新的截图默认设置迁移（旧配置只迁移一次）
        if legacy_schema:
            obj.settings_schema = 2
            obj.export_cover_file = True
            obj.overwrite_cover_file = True
            obj.export_lyrics_file = True
            obj.overwrite_lyrics_file = True
            obj.organize_songs = "none"
            obj.lyric_overwrite = True
            obj.lyric_remove_timestamps = True
            obj.lyric_remove_blank = True
            obj.lyric_normalize_time = "xx"
            obj.lyric_layout = "en_left"
            obj.save_lrc_with_tags = True
            obj.cover_search_album = True
            obj.cover_resolution = 2000
            obj.cover_max_kb = 2000
            obj.max_workers = 6
            if obj.rename_format in ("", "{artist} - {title}"):
                obj.rename_format = "{title} - {artist}"
        # 兼容旧版 ID3 方案：只保留两个标准选项，旧方案映射到 UTF-16
        if obj.id3_plan not in ("v23_utf16", "v24_utf8"):
            obj.id3_plan = "v23_utf16"
        if obj.language not in ("zh_CN", "zh_TW", "en_US"):
            obj.language = "zh_CN"
        if obj.cover_format not in ("auto", "jpg"):
            obj.cover_format = "auto"
        if obj.organize_songs not in ("none", "artist", "album"):
            obj.organize_songs = "none"
        if not obj.rename_format:
            obj.rename_format = "{title} - {artist}"
        # 补齐新增源
        for sid in DEFAULT_SOURCE_ORDER:
            obj.sources_enabled.setdefault(sid, DEFAULT_SOURCE_ENABLED[sid])
            if sid not in obj.source_order:
                obj.source_order.append(sid)
        obj.source_order = [s for s in obj.source_order if s in SOURCE_NAMES]
        for sid in DEFAULT_LYRIC_ENABLED:
            obj.lyric_sources.setdefault(sid, DEFAULT_LYRIC_ENABLED[sid])
        return obj

    def enabled_meta_sources(self) -> list[str]:
        """按优先级返回要查询的元数据源 id 列表；unified_source 指定时只查它一个。"""
        if self.unified_source != "auto" and self.unified_source in SOURCE_NAMES:
            return [self.unified_source]
        return [sid for sid in self.source_order
                if self.sources_enabled.get(sid, False) and sid in SOURCE_NAMES]


def config_dir() -> Path:
    from .platform_utils import is_android
    if is_android():
        # Android：使用 Qt 提供的应用私有可写配置目录，避免访问只读 HOME。
        try:
            from PySide6.QtCore import QStandardPaths
            loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
            if loc:
                return Path(loc)
        except Exception:  # noqa: BLE001
            pass
        base = os.environ.get("XDG_CONFIG_HOME") or os.environ.get("FILESDIR") or str(Path.home())
        return Path(base) / "autotagger"
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData/Roaming")
        return Path(base) / APP_NAME
    if sys.platform == "darwin":
        # macOS 标准用户配置目录：~/Library/Application Support/ZeroAutoTagger/
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path.home() / ".config" / "autotagger"


def config_file() -> Path:
    return config_dir() / "config.json"


def _legacy_config_files() -> list[Path]:
    """兼容旧版 AutoTagger 的配置路径，首次改名升级时自动沿用用户设置。"""
    out: list[Path] = []
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData/Roaming")
        out.append(Path(base) / "AutoTagger" / "config.json")
    elif sys.platform == "darwin":
        out.append(Path.home() / "Library" / "Application Support" / "AutoTagger" / "config.json")
    out.append(Path.home() / ".config" / "autotagger" / "config.json")
    return out


def load_settings() -> Settings:
    path = config_file()
    candidates = [path] + [p for p in _legacy_config_files() if p != path]
    for candidate in candidates:
        try:
            if candidate.exists():
                return Settings.from_dict(json.loads(candidate.read_text(encoding="utf-8")))
        except Exception:  # noqa: BLE001
            continue
    return Settings()


def save_settings(settings: Settings) -> bool:
    try:
        path = config_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(settings.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception:  # noqa: BLE001
        return False


@dataclass
class TrackInfo:
    """一个待处理的音频文件：读出的既有标签 + 音频技术参数。"""
    path: str
    name: str = ""
    fmt: str = ""
    size: int = 0
    duration: float = 0.0
    bitrate: int = 0
    sample_rate: int = 0
    channels: int = 0
    bits: int = 0
    codec: str = ""
    title: str = ""
    artist: str = ""
    album: str = ""
    album_artist: str = ""
    year: str = ""
    track: str = ""
    disc: str = ""
    genre: str = ""
    composer: str = ""
    lyricist: str = ""
    comment: str = ""
    copyright: str = ""
    has_tags: bool = False

    # 搜索线索：search_title/search_artist 为主关键词；search_queries 是全部候选拆法；
    # search_round1 是第一轮就并发去搜的高可信关键词；artist_hints 用于校验纯歌名结果的歌手
    search_title: str = ""
    search_artist: str = ""
    search_queries: list = field(default_factory=list)
    search_round1: list = field(default_factory=list)
    artist_hints: list = field(default_factory=list)

    def existing_fields(self) -> dict:
        return {
            "title": self.title, "artist": self.artist, "album": self.album,
            "album_artist": self.album_artist, "year": self.year,
            "track": self.track, "disc": self.disc, "genre": self.genre,
            "composer": self.composer, "lyricist": self.lyricist,
            "comment": self.comment, "copyright": self.copyright,
        }


def make_candidate(**kw) -> dict:
    base = {
        "source": "", "title": "", "artist": "", "album": "", "album_artist": "",
        "year": "", "track": "", "track_total": "", "disc": "", "disc_total": "",
        "genre": "", "composer": "", "lyricist": "", "comment": "", "copyright": "",
        "duration": 0.0, "cover_urls": [], "lyric_ref": {}, "score": 0.0,
    }
    base.update(kw)
    return base


# 统一写入的元数据字段顺序（UI 与写入共用）
META_LABELS = [
    ("title", "标题"), ("artist", "艺术家"), ("album", "专辑"),
    ("album_artist", "专辑艺术家"), ("year", "年份"), ("track", "音轨号"),
    ("disc", "碟号"), ("genre", "风格"), ("composer", "作曲"),
    ("lyricist", "作词"), ("copyright", "版权"), ("comment", "注释"),
    ("lyrics", "歌词"),
]