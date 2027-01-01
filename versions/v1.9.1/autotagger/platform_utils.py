# -*- coding: utf-8 -*-
"""平台判断与移动端环境辅助。"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def is_android() -> bool:
    """当前是否运行在 Android（PySide6 Android 部署）环境。"""
    if sys.platform.lower().startswith("android"):
        return True
    if os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_BOOTLOGO"):
        return True
    qpa = os.environ.get("QT_QPA_PLATFORM", "").lower()
    if qpa.startswith("android"):
        return True
    return False


def is_mobile() -> bool:
    """是否使用移动端界面（Android 真机，或用于预览测试的强制开关）。"""
    if os.environ.get("ZERO_AUTOTAGGER_MOBILE", "").strip() in ("1", "true", "yes"):
        return True
    return is_android()


def storage_roots() -> list[Path]:
    """返回 Android 上可浏览的存储根目录候选（存在且去重）。"""
    override = os.environ.get("ZERO_AUTOTAGGER_MOBILE_ROOT", "").strip()
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override))
    if is_android():
        candidates.extend([
            Path("/storage/emulated/0"),
            Path("/sdcard"),
            Path("/storage/emulated/0/Music"),
            Path("/storage/emulated/0/Download"),
        ])
        app_ext = os.environ.get("EXTERNAL_STORAGE")
        if app_ext:
            candidates.append(Path(app_ext))
        candidates.append(Path("/storage/emulated/0/Android/data/org.zero.zeroautotagger/files"))
    candidates.extend([
        Path.home() / "Music",
        Path.home() / "音乐",
        Path.home(),
    ])
    out: list[Path] = []
    seen: set[str] = set()
    for p in candidates:
        try:
            key = str(p)
            if key in seen:
                continue
            if p.exists() and p.is_dir():
                seen.add(key)
                out.append(p)
        except Exception:  # noqa: BLE001
            continue
    if not out:
        out.append(Path.home())
    return out


def default_storage_root() -> Path:
    roots = storage_roots()
    # 优先内部存储根目录，便于浏览 Music / Download 等全部文件夹
    for p in roots:
        if str(p) in ("/storage/emulated/0", "/sdcard"):
            return p
    return roots[0]
