# -*- mode: python ; coding: utf-8 -*-
# AutoTagger v1.5.0 macOS 通用（Intel x86_64 + Apple Silicon arm64）打包配置
# 需在 macOS 上使用 Python 3.11 universal2 + PySide6 6.4.3 + PyInstaller 5.13.2 执行。

APP_VERSION = "1.5.0"

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("README.md", "."),
        ("docs/使用说明-macOS.txt", "docs"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "PySide6.QtWebEngineCore",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtMultimedia",
        "PySide6.QtNetwork",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AutoTagger",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch="universal2",
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/AutoTagger.icns",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AutoTagger",
)

app = BUNDLE(
    coll,
    name="AutoTagger.app",
    icon="assets/AutoTagger.icns",
    bundle_identifier="com.autotagger.desktop",
    version=APP_VERSION,
    info_plist={
        "CFBundleDisplayName": "AutoTagger",
        "CFBundleName": "AutoTagger",
        "CFBundleShortVersionString": APP_VERSION,
        "CFBundleVersion": APP_VERSION,
        "LSMinimumSystemVersion": "10.15.0",
        "NSHighResolutionCapable": True,
        "NSPrincipalClass": "NSApplication",
        "CFBundleDevelopmentRegion": "zh_CN",
        "LSApplicationCategoryType": "public.app-category.music",
        "NSHumanReadableCopyright": "AutoTagger · 作者 QQ：730494540",
    },
)