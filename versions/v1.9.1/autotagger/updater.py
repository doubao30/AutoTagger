# -*- coding: utf-8 -*-
"""自动检查更新与安装。

更新顺序：Gitee 优先，其次 GitHub。每次启动后台检查一次；发现新版本后先在软件内提示并展示更新内容，
由用户点击“立即更新”后再下载并安装。
- 安装版下载 `ZeroAutoTagger-v<版本>-setup-win.exe`，静默覆盖安装并重启。
- 便携版下载 `ZeroAutoTagger-v<版本>-portable-win.exe`，并另存为 `ZeroAutoTagger-v<版本>.exe` 留在当前软件所在文件夹。
- Android 版仅检查并提示新版本，不下载 Windows 安装包（由界面引导前往发布页）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from .platform_utils import is_android

GITEE_OWNER = "zeroapp"
GITEE_REPO = "ZeroAutoTagger"
GITHUB_OWNER = "doubao30"
GITHUB_REPO = "ZeroAutoTagger"
APP_NAME = "ZeroAutoTagger"

USER_AGENT = "ZeroAutoTagger/{version} (+https://gitee.com/zeroapp/ZeroAutoTagger)"


class UpdateError(RuntimeError):
    """检查或安装更新失败。"""


@dataclass
class UpdateSource:
    name: str
    api_url: str
    download_base: str
    page_url: str


@dataclass
class UpdateInfo:
    version: str
    asset_name: str
    source_name: str
    candidates: list[tuple[str, str]] = field(default_factory=list)
    page_url: str = ""
    mode: str = "portable"
    changelog: str = ""


@dataclass
class DownloadedUpdate:
    info: UpdateInfo
    path: Path
    source_name: str


def _version_tuple(text: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", str(text or ""))
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums[:4])


def compare_versions(a: str, b: str) -> int:
    """a > b 返回 1，相等返回 0，a < b 返回 -1。"""
    ta, tb = _version_tuple(a), _version_tuple(b)
    n = max(len(ta), len(tb))
    ta += (0,) * (n - len(ta))
    tb += (0,) * (n - len(tb))
    return (ta > tb) - (ta < tb)


def _release_version(release: dict) -> str:
    for key in ("tag_name", "name", "version"):
        val = str(release.get(key) or "").strip()
        m = re.search(r"v?(\d+(?:\.\d+){1,3})", val)
        if m:
            return m.group(1)
    return ""


def release_notes(release: dict) -> str:
    """读取 Gitee / GitHub Release 中的更新日志正文。"""
    if not isinstance(release, dict):
        return ""
    for key in ("body", "description", "release_notes"):
        val = release.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _default_sources() -> list[UpdateSource]:
    """更新源固定为 Gitee 优先，失败后回退 GitHub。"""
    return [
        UpdateSource(
            name="Gitee",
            api_url=f"https://gitee.com/api/v5/repos/{GITEE_OWNER}/{GITEE_REPO}/releases?per_page=20&direction=desc",
            download_base=f"https://gitee.com/{GITEE_OWNER}/{GITEE_REPO}/releases/download",
            page_url=f"https://gitee.com/{GITEE_OWNER}/{GITEE_REPO}/releases",
        ),
        UpdateSource(
            name="GitHub",
            api_url=f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases?per_page=20",
            download_base=f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases/download",
            page_url=f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}/releases",
        ),
    ]


def updates_enabled() -> bool:
    """源码运行时默认不自动更新；可用环境变量强制开启（仅用于测试）。"""
    if os.environ.get("ZERO_AUTOTAGGER_DISABLE_UPDATE", "").strip() == "1":
        return False
    if is_android():
        return True
    if getattr(sys, "frozen", False):
        return True
    return os.environ.get("ZERO_AUTOTAGGER_FORCE_UPDATE", "").strip() == "1"


def detect_install_mode() -> str:
    """返回 portable / installer / android。"""
    if is_android():
        return "android"
    env = os.environ.get("ZERO_AUTOTAGGER_UPDATE_MODE", "").strip().lower()
    if env in ("installer", "installed", "setup"):
        return "installer"
    if env in ("portable", "zip"):
        return "portable"
    if sys.platform.startswith("win") and getattr(sys, "frozen", False):
        try:
            exe_dir = Path(sys.executable).resolve().parent
            if (exe_dir / "unins000.exe").exists():
                return "installer"
        except Exception:  # noqa: BLE001
            pass
    return "portable"


def asset_name_for(version: str, mode: str) -> str:
    if mode == "android":
        return f"{APP_NAME}-v{version}-android.apk"
    suffix = "-setup-win.exe" if mode == "installer" else "-portable-win.exe"
    return f"{APP_NAME}-v{version}{suffix}"


def portable_update_filename(version: str) -> str:
    """便携版更新下载后的本地文件名：软件名 + 版本号。"""
    ver = str(version or "").strip()
    if ver.lower().startswith("v"):
        ver = ver[1:]
    return f"{APP_NAME}-v{ver}.exe"


def portable_update_destination(info: "UpdateInfo") -> tuple[Path, str]:
    """便携版更新文件的保存位置与文件名：保持当前软件所在文件夹不变。

    - Android/测试可通过 ZERO_AUTOTAGGER_UPDATE_TARGET_DIR 指定目录；
    - 正式运行（Windows 冻结版便携版）：sys.executable 所在文件夹（桌面/下载文件夹等均跟随原 exe）；
    - 源码运行回退到临时目录，方便自测。
    """
    override = os.environ.get("ZERO_AUTOTAGGER_UPDATE_TARGET_DIR", "").strip()
    if override:
        target_dir = Path(override)
    elif getattr(sys, "frozen", False) and sys.platform.startswith("win"):
        target_dir = Path(sys.executable).resolve().parent
    else:
        target_dir = Path(tempfile.gettempdir()) / "ZeroAutoTaggerUpdate"
    return target_dir, portable_update_filename(info.version)


def _headers(version: str) -> dict[str, str]:
    return {
        "User-Agent": USER_AGENT.format(version=version),
        "Accept": "application/json, application/octet-stream;q=0.9, */*;q=0.8",
        "Cache-Control": "no-cache",
    }


def clean_child_environment(environ: dict[str, str] | None = None) -> dict[str, str]:
    """构造启动新程序用的干净环境，避免新版本继承旧 PyInstaller 临时目录。

    PyInstaller 单文件程序会在环境变量里写入 _PYI_ARCHIVE_FILE、
    _PYI_APPLICATION_HOME_DIR、_PYI_PARENT_PROCESS_LEVEL 等运行信息。安装版更新时新旧
    exe 路径相同，新进程会误以为自己是旧进程的子进程，继续使用已被删除的
    Temp\\_MEI... 目录，从而报 “Failed to load Python DLL … python312.dll”。
    启动更新脚本或新版本前必须清除这些变量，并设置 PYINSTALLER_RESET_ENVIRONMENT=1。
    """
    env = dict(os.environ if environ is None else environ)
    for key in list(env):
        if key.startswith("_PYI_") or key in ("_MEIPASS", "_MEIPASS2"):
            env.pop(key, None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def launch_executable(path: Path | str) -> None:
    """用干净环境启动新的可执行文件（便携版“立即运行新版本”使用）。"""
    target = Path(path)
    if os.name == "nt":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
        subprocess.Popen(
            [str(target)],
            env=clean_child_environment(),
            close_fds=True,
            creationflags=flags,
        )
    else:
        os.startfile(str(target))  # noqa: S606


def _is_valid_pe(path: Path) -> bool:
    """检查下载文件是否为结构完整的 Windows PE（MZ + PE 头）。"""
    try:
        with open(path, "rb") as f:
            head = f.read(64)
            if len(head) < 64 or head[:2] != b"MZ":
                return False
            offset = int.from_bytes(head[0x3C:0x40], "little")
            if offset <= 0 or offset > 4096:
                return False
            f.seek(offset)
            return f.read(4) == b"PE\x00\x00"
    except Exception:  # noqa: BLE001
        return False


def _fetch_json(url: str, version: str, timeout: float = 6.0):
    req = urllib.request.Request(url, headers=_headers(version), method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8", errors="replace"))


def _fetch_releases(source: UpdateSource, version: str, timeout: float = 6.0) -> list[dict]:
    data = _fetch_json(source.api_url, version, timeout=timeout)
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        return [data]
    return []


def _walk_asset_dicts(obj) -> list[dict]:
    found: list[dict] = []
    if isinstance(obj, dict):
        url = obj.get("browser_download_url") or obj.get("download_url")
        if isinstance(url, str) and url:
            found.append(obj)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                found.extend(_walk_asset_dicts(v))
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, (dict, list)):
                found.extend(_walk_asset_dicts(v))
    return found


def _release_assets(release: dict) -> list[tuple[str, str]]:
    assets: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in _walk_asset_dicts(release):
        url = str(item.get("browser_download_url") or item.get("download_url") or "").strip()
        if not url:
            continue
        name = str(item.get("name") or item.get("filename") or "").strip()
        if not name:
            name = Path(urlparse(url).path).name
        if name and (name, url) not in seen:
            seen.add((name, url))
            assets.append((name, url))
    return assets


def _pick_asset_url(assets: list[tuple[str, str]], asset_name: str, mode: str) -> str:
    want = asset_name.lower()
    if mode == "android":
        suffix = "-android.apk"
    elif mode == "installer":
        suffix = "-setup-win.exe"
    else:
        suffix = "-portable-win.exe"
    for name, url in assets:
        low = name.lower()
        if low == want or low.endswith(suffix):
            return url
    return ""


def _make_candidates(
    version: str,
    mode: str,
    chosen: dict[str, tuple[UpdateSource, dict]],
    all_sources: list[UpdateSource],
) -> list[tuple[str, str]]:
    """按 Gitee → GitHub 的顺序生成候选下载链接。"""
    asset_name = asset_name_for(version, mode)
    tag = f"v{version}"
    if tag.lower().startswith("vv"):
        tag = tag[1:]
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    # 严格按 Gitee → GitHub：先 API 资产链接，再标准 release 下载链接
    for src_name in ("Gitee", "GitHub"):
        for source, release in chosen.values():
            if source.name != src_name:
                continue
            url = _pick_asset_url(_release_assets(release), asset_name, mode)
            if url and url not in seen:
                out.append((source.name, url)); seen.add(url)
        for source in all_sources:
            if source.name != src_name:
                continue
            url = f"{source.download_base}/{tag}/{asset_name}"
            if url not in seen:
                out.append((source.name, url)); seen.add(url)
    return out


def check_for_update(
    current_version: str,
    mode: str | None = None,
    timeout: float = 6.0,
    sources: list[UpdateSource] | None = None,
) -> UpdateInfo | None:
    """检查更新；有更新返回 UpdateInfo，无更新返回 None；全部源失败时抛出 UpdateError。"""
    mode = mode or detect_install_mode()
    srcs = sources if sources is not None else _default_sources()
    chosen: dict[str, tuple[UpdateSource, dict]] = {}
    best_version = ""
    best_source = ""
    page_url = ""
    errors: list[str] = []

    for source in srcs:
        try:
            releases = _fetch_releases(source, current_version, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{source.name}: {type(exc).__name__}: {exc}")
            continue
        newer_release = None
        newer_version = ""
        for rel in releases:
            ver = _release_version(rel)
            if ver and compare_versions(ver, current_version) > 0:
                if not newer_version or compare_versions(ver, newer_version) > 0:
                    newer_version = ver
                    newer_release = rel
        if not newer_release or not newer_version:
            # 也记录当前源已成功响应（即使没有更新）
            if not best_version and not best_source:
                best_source = source.name
                page_url = source.page_url
            continue
        key = source.name + "|" + newer_version
        chosen[key] = (source, newer_release)
        if not best_version or compare_versions(newer_version, best_version) > 0:
            best_version = newer_version
            best_source = source.name
            page_url = source.page_url

    if not best_version:
        if len(errors) == len(srcs):
            raise UpdateError("；".join(errors[:2]) or "无法连接更新源")
        return None

    # 只保留匹配最终最高版本的 release 资产
    chosen_best: dict[str, tuple[UpdateSource, dict]] = {}
    for key, (source, rel) in chosen.items():
        if _release_version(rel) == best_version:
            chosen_best[key] = (source, rel)
    # 更新日志优先取 Gitee，其次 GitHub
    changelog = ""
    for src_name in ("Gitee", "GitHub"):
        for source, rel in chosen_best.values():
            if source.name == src_name:
                note = release_notes(rel)
                if note:
                    changelog = note
                    break
        if changelog:
            break
    candidates = _make_candidates(best_version, mode, chosen_best, srcs)
    return UpdateInfo(
        version=best_version,
        asset_name=asset_name_for(best_version, mode),
        source_name=best_source or "Gitee",
        candidates=candidates,
        page_url=page_url,
        mode=mode,
        changelog=changelog,
    )


def download_update(
    info: UpdateInfo,
    dest_dir: Path | str | None = None,
    progress=None,
    timeout: float = 30.0,
    current_version: str = "",
    filename: str | None = None,
) -> DownloadedUpdate:
    """按候选顺序下载更新文件，Gitee 失败自动回退 GitHub。

    dest_dir/filename 可指定保存位置与文件名（便携版由界面传入当前 exe 目录和
    “软件名-v版本号.exe”）；不指定时沿用 info.asset_name 与临时目录。
    """
    dest_dir = Path(dest_dir) if dest_dir else Path(tempfile.gettempdir()) / "ZeroAutoTaggerUpdate"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / (filename or info.asset_name)
    errors: list[str] = []
    for source_name, url in info.candidates:
        part = dest.with_name(dest.name + ".part")
        try:
            req = urllib.request.Request(url, headers=_headers(current_version or info.version), method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                done = 0
                with open(part, "wb") as f:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        done += len(chunk)
                        if progress:
                            try:
                                progress(done, total, source_name)
                            except Exception:  # noqa: BLE001
                                pass
            actual = part.stat().st_size
            if total > 0 and actual != total:
                raise UpdateError(f"下载不完整（已下载 {actual} / {total} 字节）")
            if actual < 1024 * 1024:
                raise UpdateError(f"下载文件过小（{actual} 字节）")
            with open(part, "rb") as f:
                magic = f.read(2)
            if info.mode == "android" or dest.suffix.lower() == ".apk":
                if magic != b"PK":
                    raise UpdateError("下载的文件不是有效的 Android APK 安装包")
            else:
                if magic != b"MZ" or not _is_valid_pe(part):
                    raise UpdateError("下载的文件不是有效的 Windows 可执行程序")
            part.replace(dest)
            return DownloadedUpdate(info=info, path=dest, source_name=source_name)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{source_name}: {type(exc).__name__}: {exc}")
            try:
                if part.exists():
                    part.unlink()
            except Exception:  # noqa: BLE001
                pass
    raise UpdateError("Gitee 与 GitHub 均下载失败：" + "；".join(errors[:3]))


def build_apply_script(mode: str, downloaded: Path | str, target_exe: Path | str) -> str:
    """生成退出后安装/替换并重启的 Windows 批处理脚本内容。"""
    d = str(Path(downloaded).resolve())
    t = str(Path(target_exe).resolve())
    # 清理旧 PyInstaller 单文件进程留下的环境变量并强制新进程重置环境，
    # 否则安装版更新后新 exe 会沿用已删除的旧 _MEI 临时目录而报 DLL 加载失败。
    clean_env = (
        "set \"_PYI_APPLICATION_HOME_DIR=\"\r\n"
        "set \"_PYI_ARCHIVE_FILE=\"\r\n"
        "set \"_PYI_PARENT_PROCESS_LEVEL=\"\r\n"
        "set \"_PYI_SPLASH_IPC=\"\r\n"
        "set \"_MEIPASS=\"\r\n"
        "set \"_MEIPASS2=\"\r\n"
        "set \"PYINSTALLER_RESET_ENVIRONMENT=1\"\r\n"
    )
    if mode == "installer":
        return (
            "@echo off\r\n"
            "chcp 65001 >nul\r\n"
            + clean_env
            + "timeout /t 2 /nobreak >nul\r\n"
            f'start "" /wait "{d}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /FORCECLOSEAPPLICATIONS\r\n'
            "timeout /t 1 /nobreak >nul\r\n"
            f'start "" "{t}"\r\n'
            'del "%~f0" >nul 2>&1\r\n'
        )
    return (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        + clean_env
        + "timeout /t 2 /nobreak >nul\r\n"
        ":retry\r\n"
        f'move /y "{d}" "{t}" >nul 2>&1\r\n'
        "if errorlevel 1 (\r\n"
        "  timeout /t 1 /nobreak >nul\r\n"
        "  goto retry\r\n"
        ")\r\n"
        f'start "" "{t}"\r\n'
        'del "%~f0" >nul 2>&1\r\n'
    )


def apply_update(downloaded: DownloadedUpdate, current_exe: Path | str | None = None) -> Path:
    """启动更新脚本并返回脚本路径；调用方随后应立即退出程序。"""
    if not sys.platform.startswith("win") and not os.environ.get("ZERO_AUTOTAGGER_FORCE_APPLY"):
        raise UpdateError("自动安装更新仅支持 Windows")
    exe = Path(current_exe) if current_exe else Path(sys.executable).resolve()
    mode = downloaded.info.mode
    if mode == "installer":
        target_exe = exe
    else:
        target_exe = exe
    script = build_apply_script(mode, downloaded.path, target_exe)
    cmd_path = downloaded.path.parent / "zero_autotagger_apply_update.cmd"
    cmd_path.write_text(script, encoding="utf-8", newline="")
    if sys.platform.startswith("win"):
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(
            ["cmd.exe", "/c", str(cmd_path)],
            env=clean_child_environment(),
            creationflags=flags,
            close_fds=True,
        )
    return cmd_path


def offer_manual_download_url(info: UpdateInfo) -> str:
    return info.page_url or "https://gitee.com/zeroapp/ZeroAutoTagger/releases"
