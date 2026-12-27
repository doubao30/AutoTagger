# -*- coding: utf-8 -*-
"""Zero Auto Tagger 入口：默认启动图形界面；--cli 为命令行批处理（自测/自动化）。"""
from __future__ import annotations

import argparse
import sys
import time


def run_cli(argv: list[str]) -> int:
    import argparse
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--log", default="")
    pre_args, _ = pre.parse_known_args(argv)
    if pre_args.log:
        try:
            log_stream = open(pre_args.log, "w", encoding="utf-8", buffering=1)
            sys.stdout = log_stream
            sys.stderr = log_stream
        except Exception:  # noqa: BLE001
            pass
    elif sys.stdout is None:  # --windowed 的 exe 没有控制台
        import os
        devnull = open(os.devnull, "w", encoding="utf-8")
        sys.stdout = devnull
        sys.stderr = devnull
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    from autotagger.models import load_settings, save_settings
    from autotagger.tagwriter import read_track
    from autotagger.engine import process_track, scan_files

    parser = argparse.ArgumentParser(prog="ZeroAutoTagger", description="Zero Auto Tagger 音乐标签工坊 命令行模式")
    parser.add_argument("--cli", action="store_true", help="命令行批处理模式")
    parser.add_argument("--dir", action="append", default=[], help="要处理的目录（可多次指定）")
    parser.add_argument("--file", action="append", default=[], help="要处理的文件（可多次指定）")
    parser.add_argument("--no-lyric", action="store_true", help="不下载歌词")
    parser.add_argument("--no-tags", action="store_true", help="只下载封面/歌词，不写标签")
    parser.add_argument("--dry-run", action="store_true", help="只匹配，不写任何文件")
    parser.add_argument("--overwrite-lyric", action="store_true", help="已存在的 .lrc 也重新生成")
    parser.add_argument("--config", default="", help="指定配置文件路径")
    parser.add_argument("--log", default="", help="把命令行输出同时写入日志文件（--windowed 的 exe 用）")
    parser.add_argument("--limit", type=int, default=0, help="只处理前 N 首")
    args = parser.parse_args(argv)

    settings = load_settings()
    if args.config:
        import json
        from pathlib import Path
        from autotagger.models import Settings
        try:
            settings = Settings.from_dict(json.loads(Path(args.config).read_text(encoding="utf-8")))
        except Exception as exc:  # noqa: BLE001
            print(f"[!] 读取配置失败，使用默认设置: {exc}")
    if args.no_lyric:
        settings.lyrics_enabled = False
    if args.no_tags:
        settings.write_tags = False
    if args.overwrite_lyric:
        settings.lyric_overwrite = True

    files: list[str] = []
    for directory in args.dir:
        # 把命令行 --dir 当作音乐根目录（仅本次运行，不写回配置），
        # 这样按歌手/专辑整理时 picture 文件夹能与歌手文件夹并列。
        try:
            from pathlib import Path
            root = str(Path(directory).resolve())
            if root not in settings.work_dirs:
                settings.work_dirs.append(root)
            if root not in settings.active_dirs:
                settings.active_dirs.append(root)
        except Exception:  # noqa: BLE001
            pass
        files.extend(scan_files([directory], settings.recursive))
    for f in args.file:
        if f.lower().endswith(tuple(__import__("autotagger.tagwriter", fromlist=["SUPPORTED_EXTS"]).SUPPORTED_EXTS)):
            files.append(f)
    # 去重保持顺序
    files = list(dict.fromkeys(files))
    if args.limit > 0:
        files = files[: args.limit]
    if not files:
        print("[!] 没有找到可处理的音频文件")
        return 2

    print(f"[*] Zero Auto Tagger 命令行模式：共 {len(files)} 个文件")
    print(f"[*] 启用数据源: {', '.join(settings.enabled_meta_sources())}")
    print(f"[*] 歌词布局: {settings.lyric_layout} · 繁简: {settings.lyric_zh_convert} · 翻译: {settings.lyric_translate} · 编码: {settings.lyric_encoding}")
    started = time.time()
    ok = failed = matched = 0
    for index, path in enumerate(files):
        print(f"\n[{index + 1}/{len(files)}] {path}")
        try:
            track = read_track(path)
        except Exception as exc:  # noqa: BLE001
            print(f"  × 读取失败: {exc}")
            failed += 1
            continue
        if args.dry_run:
            settings.write_tags = False
            settings.lyrics_enabled = False
            settings.embed_cover = False
            settings.export_cover_file = False
            settings.rename_enabled = False
            settings.organize_songs = "none"
        try:
            res = process_track(track, settings, log=print)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            failed += 1
            continue
        if res.get("ok"):
            ok += 1
        else:
            failed += 1
        if res.get("matched"):
            matched += 1
    print(f"\n[*] 完成：成功 {ok} · 未完全成功 {failed} · 匹配 {matched} · 用时 {time.time() - started:.1f}s")
    return 0 if failed == 0 else 1


def main() -> int:
    if "--cli" in sys.argv:
        return run_cli(sys.argv[1:])
    from autotagger.ui_main import launch_gui
    return launch_gui(sys.argv)


if __name__ == "__main__":
    sys.exit(main())