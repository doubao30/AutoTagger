# -*- coding: utf-8 -*-
"""Zero Auto Tagger v1.9.1 主窗口：仿 MusicTag 布局（菜单 + 大图标工具栏 + 左侧标签/封面面板 + 右侧列表）。"""
from __future__ import annotations

import copy
import os
import subprocess
import sys
import time
from pathlib import Path

from PySide6.QtCore import QObject, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QActionGroup, QBrush, QColor, QDesktopServices, QFont, QIcon
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QDockWidget, QFileDialog, QFormLayout, QFrame, QGridLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QMainWindow, QMenu,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
    QSplitter, QStatusBar, QTableWidget, QTableWidgetItem, QTextBrowser, QToolBar, QToolButton,
    QVBoxLayout, QWidget,
)

from . import engine as eng
from . import icons, theme, updater
from .platform_utils import is_android, is_mobile
from .i18n import L, set_language
from .models import (
    APP_TITLE, APP_VERSION, AUTHOR_EMAIL, META_LABELS, SOURCE_NAMES, Settings,
    load_settings, save_settings,
)
from .tagwriter import SUPPORTED_EXTS, read_track
from .textutil import format_duration, human_size

EDIT_FIELDS = [
    "title", "artist", "album", "album_artist", "year", "track", "disc",
    "genre", "composer", "lyricist", "copyright", "comment",
]
FIELD_LABELS = {
    "title": "标题", "artist": "艺术家", "album": "专辑",
    "album_artist": "专辑艺术家", "year": "年份", "track": "音轨号",
    "disc": "碟号", "genre": "风格", "composer": "作曲",
    "lyricist": "作词", "copyright": "版权", "comment": "注释",
}
COLUMNS = [
    ("status", "状态"), ("file", "文件名"), ("title", "标题"), ("artist", "艺术家"),
    ("album", "专辑"), ("year", "年份"), ("track", "音轨号"), ("disc", "碟号"),
    ("genre", "风格"), ("cover", "封面"), ("lyrics", "歌词"), ("source", "来源"),
    ("duration", "时长"), ("size", "大小"),
]
COL_WIDTHS = [78, 220, 160, 150, 150, 56, 58, 56, 96, 46, 46, 86, 70, 76]


def _resource_dirs() -> list[Path]:
    """返回可能存放 README / 图标等资源的目录（兼容 Windows 与 macOS .app）。"""
    dirs: list[Path] = []
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        if sys.platform == "darwin":
            # .app/Contents/MacOS/ZeroAutoTagger → Contents / Contents/Resources / Contents/Frameworks
            dirs.extend([exe_dir.parent, exe_dir.parent / "Resources", exe_dir.parent / "Frameworks"])
        dirs.append(exe_dir)
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass:
            dirs.append(Path(meipass))
    else:
        dirs.append(Path(__file__).resolve().parent.parent)
    out: list[Path] = []
    for d in dirs:
        if d not in out:
            out.append(d)
    return out


# ====================================================================== 后台线程
class WorkerSignals(QObject):
    row_done = Signal(int, dict)
    log = Signal(str)
    progress = Signal(int, int)
    done = Signal()


class TagWorker(QThread):
    """在后台线程里逐首处理；mode: full / cover / lyrics / extract。"""

    def __init__(self, jobs: list[tuple[int, str, bytes]], settings: Settings, mode: str, parent=None):
        super().__init__(parent)
        self.jobs = jobs
        self.settings = copy.deepcopy(settings)
        self.mode = mode
        self._stop = False
        self.signals = WorkerSignals()

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        total = len(self.jobs)
        for i, (uid, path, extra_cover) in enumerate(self.jobs, 1):
            if self._stop:
                self.signals.log.emit("[!] 已停止后续任务")
                break
            self.signals.progress.emit(i, total)
            try:
                track = read_track(path)
            except Exception as exc:  # noqa: BLE001
                self.signals.row_done.emit(uid, {
                    "path": path, "name": Path(path).name, "ok": False, "matched": False,
                    "status": "读取失败", "message": f"读取失败: {type(exc).__name__}: {exc}",
                    "source": "", "meta": {},
                })
                continue
            try:
                log = lambda msg: self.signals.log.emit(msg)  # noqa: E731
                if self.mode == "cover":
                    res = eng.process_cover_only(track, self.settings, log=log)
                elif self.mode == "lyrics":
                    res = eng.process_lyrics_only(track, self.settings, log=log)
                elif self.mode == "extract":
                    res = eng.extract_cover_to_file(track, self.settings, extra_cover=extra_cover or b"", log=log)
                else:
                    res = eng.process_track(track, self.settings, log=log)
                res.setdefault("path", path)
                res.setdefault("name", Path(path).name)
                self.signals.row_done.emit(uid, res)
            except Exception as exc:  # noqa: BLE001
                import traceback
                self.signals.log.emit(traceback.format_exc())
                self.signals.row_done.emit(uid, {
                    "path": path, "name": Path(path).name, "ok": False, "matched": False,
                    "status": "失败", "message": f"{type(exc).__name__}: {exc}",
                    "source": "", "meta": {},
                })
        self.signals.done.emit()



class UpdateWorker(QThread):
    """后台检查更新并按需下载；默认只检查，不自动下载。

    更新源顺序：Gitee 优先，失败时回退 GitHub。发现新版本后由 UpdateDialog 展示更新日志，
    用户点击“立即更新”后才用 download=True 下载并安装。
    """

    done = Signal(object)
    progress = Signal(int, int, str)

    def __init__(self, current_version: str, parent=None, download: bool = False, info=None):
        super().__init__(parent)
        self.current_version = current_version
        self.download = download
        self.info = info

    def run(self) -> None:
        try:
            info = self.info or updater.check_for_update(self.current_version)
            if info is None:
                self.done.emit({"status": "none"})
                return
            if not self.download or not updater.updates_enabled():
                self.done.emit({"status": "found", "info": info})
                return
            self.progress.emit(0, 0, f"发现新版本 v{info.version}，正在从 {info.source_name} 下载更新...")
            if info.mode == "portable":
                target_dir, target_name = updater.portable_update_destination(info)
                downloaded = updater.download_update(
                    info,
                    dest_dir=target_dir,
                    filename=target_name,
                    progress=lambda done, total, src: self.progress.emit(done, total, src),
                    current_version=self.current_version,
                )
            else:
                downloaded = updater.download_update(
                    info,
                    progress=lambda done, total, src: self.progress.emit(done, total, src),
                    current_version=self.current_version,
                )
            self.done.emit({"status": "ready", "info": info, "downloaded": downloaded})
        except Exception as exc:  # noqa: BLE001
            self.done.emit({"status": "error", "message": str(exc)})


class UpdateDialog(QDialog):
    """更新提示框：显示新版本号与完整更新内容，用户点击“立即更新”后才开始下载。"""

    def __init__(self, info: updater.UpdateInfo, parent=None):
        super().__init__(parent)
        self.info = info
        self.setWindowTitle(f"发现新版本 v{info.version}")
        if is_mobile():
            self.setMinimumSize(320, 360)
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                self.resize(max(320, min(g.width(), 560)), max(360, min(g.height() - 60, 620)))
            else:
                self.resize(420, 560)
        else:
            self.setMinimumSize(560, 420)
            self.resize(620, 500)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        if is_mobile():
            lay.setContentsMargins(16, 16, 16, 16)

        title = QLabel(f"发现新版本 v{info.version}")
        title.setStyleSheet("font-size:18px; font-weight:700; color:#1f2d3d;")
        lay.addWidget(title)
        sub = QLabel(f"当前版本 v{APP_VERSION} → 最新版本 v{info.version} · 更新源：{info.source_name}")
        sub.setStyleSheet("color:#666;")
        lay.addWidget(sub)

        lay.addWidget(QLabel(L("更新内容：")))
        self.notes = QTextBrowser()
        self.notes.setObjectName("update_changelog")
        self.notes.setOpenExternalLinks(False)
        text = (info.changelog or "").strip() or L("本次更新包含功能优化与问题修复。")
        if hasattr(self.notes, "setMarkdown"):
            self.notes.setMarkdown(text)
        else:
            self.notes.setPlainText(text)
        lay.addWidget(self.notes, 1)

        if info.mode == "android":
            tip_text = L("点击“前往下载”后将打开 Gitee / GitHub 发布页，请下载最新的 Android APK 安装包覆盖安装。")
        elif info.mode == "installer":
            tip_text = L("点击“立即更新”后将自动下载安装版，下载完成后自动静默安装并重启软件。")
        else:
            tip_text = (
                L("点击“立即更新”后将自动下载便携版到当前软件所在文件夹，文件名为：")
                + updater.portable_update_filename(info.version)
                + L("，下载完成后可直接运行新版本。")
            )
        tip = QLabel(tip_text)
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#666;")
        lay.addWidget(tip)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_later = QPushButton(L("稍后提醒"))
        self.btn_later.setMinimumHeight(40 if is_mobile() else 28)
        self.btn_later.clicked.connect(self.reject)
        self.btn_update = QPushButton(L("前往下载") if info.mode == "android" else L("立即更新"))
        self.btn_update.setMinimumHeight(40 if is_mobile() else 28)
        self.btn_update.setDefault(True)
        self.btn_update.setStyleSheet(
            "QPushButton{background:#2f6fb3;color:#fff;border:none;border-radius:4px;padding:6px 18px;font-weight:600;}"
            "QPushButton:hover{background:#255d98;}"
        )
        self.btn_update.clicked.connect(self.accept)
        row.addWidget(self.btn_later)
        row.addWidget(self.btn_update)
        lay.addLayout(row)


# ====================================================================== 对话框
class BatchEditDialog(QDialog):
    """组合标签编辑：只填写需要修改的项，留空表示保持原值；应用到全部选中歌曲。"""

    def __init__(self, count: int, first_meta: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(L("组合标签编辑"))
        mobile = is_mobile()
        if mobile:
            self.setMinimumSize(300, 360)
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                self.resize(max(320, min(g.width(), 520)), max(360, min(g.height() - 40, 760)))
            else:
                self.resize(400, 680)
        else:
            self.setMinimumWidth(520)
        self.values: dict[str, str] = {}
        lay = QVBoxLayout(self)
        if mobile:
            lay.setContentsMargins(12, 12, 12, 12)
        tip = QLabel(L("将同时修改选中的 %d 首歌曲。只填写需要修改的项，留空表示不修改原值。" % count))
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#555;")
        if mobile:
            lay.addWidget(tip)
        else:
            lay.addWidget(tip)
        g = QGroupBox(L("批量修改标签"))
        form = QFormLayout(g)
        form.setLabelAlignment(Qt.AlignLeft if mobile else Qt.AlignRight)
        if mobile:
            form.setVerticalSpacing(8)
        self.edits: dict[str, QLineEdit] = {}
        for key, label in (
            ("title", "标题"), ("artist", "艺术家"), ("album", "专辑"),
            ("album_artist", "专辑艺术家"), ("year", "年份"), ("track", "音轨号"),
            ("disc", "碟号"), ("genre", "风格"), ("lyricist", "作词"),
            ("composer", "作曲"), ("copyright", "版权"), ("comment", "注释"),
        ):
            ed = QLineEdit()
            ed.setPlaceholderText(L("留空不修改"))
            ed.setToolTip(L("当前值：") + str(first_meta.get(key) or "（空）"))
            if mobile:
                ed.setMinimumHeight(42)
            form.addRow(L(label), ed)
            self.edits[key] = ed
        note = QLabel(L("修改后请点击“保存标签”写入文件；若启用了自动重命名，保存时会按模板重命名音频文件。"))
        note.setWordWrap(True)
        note.setStyleSheet("color:#666;")
        if mobile:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            wrap = QWidget()
            wl = QVBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setSpacing(8)
            wl.addWidget(g)
            wl.addWidget(note)
            wl.addStretch(1)
            scroll.setWidget(wrap)
            lay.addWidget(scroll, 1)
        else:
            lay.addWidget(g)
            lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(L("应用到选中歌曲"))
        bb.button(QDialogButtonBox.Cancel).setText(L("取消"))
        if mobile:
            for b in bb.buttons():
                b.setMinimumHeight(44)
        bb.accepted.connect(self._accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _accept(self) -> None:
        self.values = {k: ed.text().strip() for k, ed in self.edits.items() if ed.text().strip()}
        if not self.values:
            QMessageBox.information(self, L("组合标签编辑"), L("没有填写任何要修改的项。"))
            return
        self.accept()


class DirManagerDialog(QDialog):
    """管理已保存的工作目录。"""

    def __init__(self, dirs: list[str], active: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle(L("管理目录"))
        if is_mobile():
            self.setMinimumSize(300, 360)
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                self.resize(max(320, min(g.width(), 520)), max(360, min(g.height() - 40, 720)))
            else:
                self.resize(400, 640)
        else:
            self.resize(600, 420)
        self.chosen: str = ""
        self._dirs = list(dirs)
        self._active = set(active)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(L("已保存的工作目录：双击或点击“设为当前工作目录”立即加载。")))
        self.listw = QListWidget()
        self._refresh()
        lay.addWidget(self.listw, 1)
        row = QHBoxLayout()
        b_add = QPushButton(L("添加目录..."))
        b_del = QPushButton(L("移除"))
        b_use = QPushButton(L("设为当前工作目录"))
        row.addWidget(b_add)
        row.addWidget(b_del)
        row.addStretch(1)
        row.addWidget(b_use)
        lay.addLayout(row)
        b_close = QPushButton(L("关闭"))
        brow = QHBoxLayout()
        brow.addStretch(1)
        brow.addWidget(b_close)
        lay.addLayout(brow)
        b_add.clicked.connect(self._add)
        b_del.clicked.connect(self._del)
        b_use.clicked.connect(self._use)
        b_close.clicked.connect(self.reject)
        self.listw.itemDoubleClicked.connect(lambda _: self._use())

    def _refresh(self) -> None:
        self.listw.clear()
        for d in self._dirs:
            prefix = "● " if d in self._active else "   "
            self.listw.addItem(prefix + d)

    def _add(self) -> None:
        if is_mobile():
            from .mobile_ui import choose_directory_mobile
            d = choose_directory_mobile(self, "", L("添加目录"))
        else:
            d = QFileDialog.getExistingDirectory(self, L("添加目录"), str(Path.home()))
        if d and d not in self._dirs:
            self._dirs.append(d)
            self._refresh()

    def _del(self) -> None:
        r = self.listw.currentRow()
        if r >= 0:
            d = self._dirs.pop(r)
            self._active.discard(d)
            self._refresh()

    def _use(self) -> None:
        r = self.listw.currentRow()
        if r >= 0:
            self.chosen = self._dirs[r]
            self.accept()

    def dirs(self) -> list[str]:
        return list(self._dirs)


# ====================================================================== 主窗口
class MainWindow(QMainWindow):
    def __init__(self, settings: Settings | None = None):
        super().__init__()
        self.settings = settings or load_settings()
        set_language(self.settings.language)
        self.rows: list[dict] = []
        self._uid_map: dict[int, dict] = {}
        self._paths_index: set[str] = set()
        self._uid_counter = 0
        self._loading_fields = False
        self._undo: list[dict] = []
        self.worker: TagWorker | None = None
        self._busy = False
        self._selected_uid_sig: tuple[int, ...] = ()
        self._update_worker: UpdateWorker | None = None
        self._update_silent = True

        self.setObjectName("mainWindow")
        self.setWindowIcon(icons.app_icon())
        self.resize(1440, 880)
        self.setMinimumSize(1120, 680)
        self.setStyleSheet(theme.STYLESHEET + """
QMainWindow#mainWindow { background: #f0f0f0; }
QToolBar#mainToolBar { background: #f4f6f9; border: none; border-bottom: 1px solid #cfd6df; spacing: 1px; padding: 3px 6px; }
QToolBar#mainToolBar QToolButton { min-width: 70px; padding: 5px 4px 4px 4px; border: 1px solid transparent; border-radius: 3px; background: transparent; font-size: 11px; }
QToolBar#mainToolBar QToolButton:hover { background: #e5f1fb; border-color: #9cc8ea; }
QToolBar#mainToolBar QToolButton:pressed { background: #cce4f7; border-color: #5a9bd5; }
QToolBar#mainToolBar QToolButton:disabled { color: #a4a8ad; }
QToolBar::separator { background: #c8cdd4; width: 1px; margin: 8px 6px; }
QSplitter::handle { background: #d5dbe2; }
QFrame#leftPanel { background: #f8fafc; border-right: 1px solid #cfd6df; }
QLabel#panelTitle { font-size: 13px; font-weight: bold; color: #1f3a5f; }
QLabel#coverBox { background: #ffffff; border: 1px solid #c2c9d2; color: #8a9099; }
QLabel#muted { color: #666666; }
QLineEdit:disabled { background: #f2f4f7; color: #8a9099; }
""")
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_central()
        self._build_statusbar()
        self._build_log_dock()
        self._retranslate()
        self._update_actions()
        QTimer.singleShot(0, self._startup_load)

    # ------------------------------------------------------------------ 动作
    def _act(self, key: str, text: str, icon: str = "", slot=None, shortcut: str = "",
             checkable: bool = False, tip: str = "") -> QAction:
        act = QAction(text, self)
        if icon:
            act.setIcon(icons.make_icon(icon, 30))
        if slot:
            act.triggered.connect(slot)
        if shortcut:
            act.setShortcut(shortcut)
        act.setCheckable(checkable)
        if tip:
            act.setToolTip(tip)
        act.setData(key)
        self.actions[key] = act
        return act

    def _build_actions(self) -> None:
        self.actions: dict[str, QAction] = {}
        self._act("change_dir", "改变工作目录", "change_workdir", self._change_work_dir,
                  tip="选择并立即加载一个新的工作目录")
        self._act("manage_dirs", "管理目录", "manage_workdir", self._manage_dirs,
                  tip="管理已保存的工作目录")
        self._act("add_dir", "添加目录", "add_workdir", self._add_dir,
                  tip="把目录加入工作目录列表并加载")
        self._act("add_files", "添加文件", "add_file", self._add_files,
                  tip="添加单个或多个音频文件到列表")
        self._act("save_tags", "保存标签", "save", self._save_tags, "Ctrl+S",
                  tip="把左侧标签、封面写入选中歌曲，并按设置保存歌词/重命名")
        self._act("clear_tags", "清除标签", "clear", self._clear_tags,
                  tip="清除选中歌曲的内嵌标签与封面")
        self._act("undo", "撤销", "undo", self._undo_last, "Ctrl+Z",
                  tip="撤销上一次字段修改或清除操作")
        self._act("select_all", "全选", "select_all", self._select_all, "Ctrl+A",
                  tip="选中列表中的全部歌曲")
        self._act("deselect", "取消选定", "deselect", self._deselect_all, "Esc",
                  tip="取消当前所有选中")
        self._act("refresh", "刷新", "refresh", self._refresh, "F5",
                  tip="重新读取当前工作目录或刷新选中歌曲标签")
        self._act("write_cover", "写入封面", "cover", self._write_cover,
                  tip="为选中歌曲匹配并写入封面")
        self._act("add_lyrics", "下载歌词", "lyrics", self._add_lyrics,
                  tip="为选中歌曲下载歌词并另存为 LRC（标签源优先）")
        self._act("combo_tags", "组合标签编辑", "batch_edit", self._combo_tags,
                  tip="批量修改专辑、年份、音轨、碟号、风格、歌手等标签")
        self._act("one_click", "一键补全元数据", "auto_all", self._one_click,
                  tip="对列表中的全部歌曲执行：元数据 + 封面 + 歌词 + 重命名")
        self._act("extract_cover", "提取封面", "extract_cover", self._extract_cover,
                  tip="把选中歌曲的封面提取到 picture 文件夹（整理歌曲时在音乐根目录，与歌手/专辑文件夹并列）")

        self._act("remove_rows", "从列表移除", "", self._remove_selected, "Delete")
        self._act("clear_list", "清空列表", "", self._clear_list)
        self._act("exit", "退出", "", self.close, "Ctrl+Q")
        self._act("settings", "选项 / 设置...", "auto_all", self._open_settings, "Ctrl+,")
        self._act("toggle_left", "显示 / 隐藏标签面板", "", self._toggle_left, checkable=True)
        self.actions["toggle_left"].setChecked(True)
        self._act("toggle_log", "显示处理日志", "", self._toggle_log, checkable=True)
        self._act("help", "使用说明", "", self._show_help, "F1")
        self._act("contact_email", "有问题？请发邮件", "", self._show_contact_email,
                  tip=f"复制作者邮箱：{AUTHOR_EMAIL}")
        self._act("check_update", "检查更新", "refresh", self._check_updates_manual,
                  tip="从 Gitee（优先）或 GitHub 检查并自动安装新版本")
        self._act("about", "关于 Zero Auto Tagger", "app", self._show_about)
        self._act("batch_selected", "完整流程处理选中歌曲", "auto_all", self._run_full_selected)

        # 语言
        self.lang_group = QActionGroup(self)
        self.lang_group.setExclusive(True)
        self.lang_actions: dict[str, QAction] = {}
        for code, name in (("zh_CN", "简体中文"), ("zh_TW", "繁體中文"), ("en_US", "English")):
            a = QAction(name, self)
            a.setCheckable(True)
            a.setChecked(self.settings.language == code)
            a.triggered.connect(lambda checked=False, c=code: self._set_language(c))
            self.lang_group.addAction(a)
            self.lang_actions[code] = a
        # 标签源菜单
        self.source_actions: dict[str, QAction] = {}
        for sid in self.settings.source_order:
            a = QAction(SOURCE_NAMES.get(sid, sid), self)
            a.setCheckable(True)
            a.setChecked(bool(self.settings.sources_enabled.get(sid, False)))
            a.triggered.connect(lambda checked, s=sid: self._toggle_source(s, checked))
            self.source_actions[sid] = a
        a_lr = QAction("LRCLIB 歌词库", self)
        a_lr.setCheckable(True)
        a_lr.setChecked(bool(self.settings.lyric_sources.get("lrclib", True)))
        a_lr.triggered.connect(lambda checked: self._toggle_source("lrclib", checked))
        self.source_actions["lrclib"] = a_lr

        self._undo_shortcut = self.actions["undo"].shortcut()

    def _build_menus(self) -> None:
        mb = self.menuBar()
        self.menu_file = mb.addMenu("文件")
        self.menu_edit = mb.addMenu("编辑")
        self.menu_view = mb.addMenu("视图")
        self.menu_tools = mb.addMenu("工具")
        self.menu_lang = mb.addMenu("语言")
        self.menu_help = mb.addMenu("帮助")
        self.menu_batch = mb.addMenu("批量")
        self.menu_sources = mb.addMenu("标签源")

        self.menu_file.addActions([self.actions["change_dir"], self.actions["manage_dirs"],
                                   self.actions["add_dir"], self.actions["add_files"]])
        self.menu_file.addSeparator()
        self.menu_file.addActions([self.actions["remove_rows"], self.actions["clear_list"]])
        self.menu_file.addSeparator()
        self.menu_file.addAction(self.actions["exit"])

        self.menu_edit.addAction(self.actions["undo"])
        self.menu_edit.addSeparator()
        self.menu_edit.addActions([self.actions["select_all"], self.actions["deselect"]])
        self.menu_edit.addSeparator()
        self.menu_edit.addActions([self.actions["save_tags"], self.actions["clear_tags"]])
        self.menu_edit.addSeparator()
        self.menu_edit.addAction(self.actions["combo_tags"])

        self.menu_view.addActions([self.actions["refresh"], self.actions["toggle_left"],
                                   self.actions["toggle_log"]])

        self.menu_tools.addAction(self.actions["settings"])

        for code in ("zh_CN", "zh_TW", "en_US"):
            self.menu_lang.addAction(self.lang_actions[code])

        self.menu_help.addActions([self.actions["help"], self.actions["check_update"],
                                    self.actions["contact_email"], self.actions["about"]])

        self.menu_batch.addActions([self.actions["one_click"], self.actions["write_cover"],
                                    self.actions["add_lyrics"], self.actions["combo_tags"],
                                    self.actions["extract_cover"]])
        self.menu_batch.addSeparator()
        self.menu_batch.addAction(self.actions["batch_selected"])

        for sid, a in self.source_actions.items():
            self.menu_sources.addAction(a)
        self.menu_sources.addSeparator()
        self.act_source_settings = QAction(icons.make_icon("manage_workdir", 20), "标签源设置...", self)
        self.act_source_settings.triggered.connect(lambda: self._open_settings(initial_page=0))
        self.menu_sources.addAction(self.act_source_settings)

    def _build_toolbar(self) -> None:
        tb = QToolBar("工具栏", self)
        tb.setObjectName("mainToolBar")
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        tb.setIconSize(QSize(46, 46))
        self.addToolBar(Qt.TopToolBarArea, tb)
        self.toolbar = tb
        seq = [
            ("change_dir", None), ("manage_dirs", None), ("add_dir", None), ("add_files", None),
            (None, None),
            ("save_tags", None), ("clear_tags", None), ("undo", None),
            (None, None),
            ("select_all", None), ("deselect", None),
            (None, None),
            ("refresh", None),
            (None, None),
            ("write_cover", None), ("add_lyrics", None), ("combo_tags", None),
            ("one_click", None), ("extract_cover", None),
        ]
        for key, _ in seq:
            if key is None:
                tb.addSeparator()
            else:
                tb.addAction(self.actions[key])

    # ------------------------------------------------------------------ 中央区域
    def _build_central(self) -> None:
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        self.splitter = splitter

        # 左侧：封面 + 可编辑字段 + 歌词预览
        left = QFrame()
        left.setObjectName("leftPanel")
        left.setMinimumWidth(300)
        left.setMaximumWidth(390)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(10, 8, 10, 8)
        lv.setSpacing(6)

        top_row = QHBoxLayout()
        self.lbl_panel_title = QLabel("歌曲信息")
        self.lbl_panel_title.setObjectName("panelTitle")
        self.lbl_sel_info = QLabel("未选中")
        self.lbl_sel_info.setObjectName("muted")
        top_row.addWidget(self.lbl_panel_title)
        top_row.addStretch(1)
        top_row.addWidget(self.lbl_sel_info)
        lv.addLayout(top_row)

        cover_row = QHBoxLayout()
        self.cover_label = QLabel("无封面")
        self.cover_label.setObjectName("coverBox")
        self.cover_label.setFixedSize(168, 168)
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setWordWrap(True)
        cover_row.addWidget(self.cover_label)
        cinfo = QVBoxLayout()
        self.lbl_cover_info = QLabel("封面\n—")
        self.lbl_cover_info.setObjectName("muted")
        self.lbl_cover_info.setWordWrap(True)
        self.lbl_cover_info.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        cinfo.addWidget(self.lbl_cover_info)
        cover_btns = QHBoxLayout()
        b_cover = QPushButton("写入封面")
        b_cover.clicked.connect(self._write_cover)
        self.left_cover_btn = b_cover
        cover_btns.addWidget(b_cover)
        cinfo.addLayout(cover_btns)
        cinfo.addStretch(1)
        cover_row.addLayout(cinfo, 1)
        lv.addLayout(cover_row)

        # 字段滚动区
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        fw = QWidget()
        form = QFormLayout(fw)
        form.setContentsMargins(0, 2, 2, 2)
        form.setSpacing(5)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.field_edits: dict[str, QLineEdit] = {}
        self.field_labels: dict[str, QLabel] = {}
        for key in EDIT_FIELDS:
            ed = QLineEdit()
            ed.textEdited.connect(lambda text, k=key: self._on_field_edited(k, text))
            lb = QLabel(FIELD_LABELS[key])
            self.field_labels[key] = lb
            self.field_edits[key] = ed
            form.addRow(lb, ed)
        scroll.setWidget(fw)
        lv.addWidget(scroll, 1)

        self.lbl_lyric_title = QLabel("歌词预览")
        self.lbl_lyric_title.setObjectName("panelTitle")
        lv.addWidget(self.lbl_lyric_title)
        self.lyric_preview = QPlainTextEdit()
        self.lyric_preview.setReadOnly(True)
        self.lyric_preview.setMaximumHeight(96)
        self.lyric_preview.setPlaceholderText("选中歌曲后显示 LRC 歌词预览")
        lv.addWidget(self.lyric_preview)
        self.lbl_lyric_info = QLabel("—")
        self.lbl_lyric_info.setObjectName("muted")
        self.lbl_lyric_info.setWordWrap(True)
        lv.addWidget(self.lbl_lyric_info)
        self.left_panel = left
        splitter.addWidget(left)

        # 右侧：歌曲表格
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.horizontalHeader().setHighlightSections(False)
        self.table.horizontalHeader().setStretchLastSection(False)
        for i, w in enumerate(COL_WIDTHS):
            self.table.setColumnWidth(i, w)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        rv.addWidget(self.table)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([360, 1060])
        self.setCentralWidget(splitter)

    def _build_statusbar(self) -> None:
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.status_label = QLabel("就绪")
        sb.addWidget(self.status_label, 1)
        self.progress_text = QLabel("")
        sb.addPermanentWidget(self.progress_text)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(220)
        self.progress.setFixedHeight(16)
        self.progress.hide()
        sb.addPermanentWidget(self.progress)
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setFixedHeight(24)
        self.stop_btn.hide()
        self.stop_btn.clicked.connect(self._stop_worker)
        sb.addPermanentWidget(self.stop_btn)

    def _build_log_dock(self) -> None:
        self.log_dock = QDockWidget("处理日志", self)
        self.log_dock.setAllowedAreas(Qt.BottomDockWidgetArea | Qt.TopDockWidgetArea)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(4000)
        self.log_dock.setWidget(self.log_view)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.log_dock)
        self.log_dock.hide()
        self.log_dock.visibilityChanged.connect(self._log_dock_visibility)

    # ------------------------------------------------------------------ 翻译
    def _retranslate(self) -> None:
        from .i18n import L as _L
        self.setWindowTitle(f"{_L(APP_TITLE)}  v{APP_VERSION}")
        # 菜单标题
        self.menu_file.setTitle(_L("文件"))
        self.menu_edit.setTitle(_L("编辑"))
        self.menu_view.setTitle(_L("视图"))
        self.menu_tools.setTitle(_L("工具"))
        self.menu_lang.setTitle(_L("语言"))
        self.menu_help.setTitle(_L("帮助"))
        self.menu_batch.setTitle(_L("批量"))
        self.menu_sources.setTitle(_L("标签源"))
        for key, act in self.actions.items():
            raw = {
                "change_dir": "改变工作目录", "manage_dirs": "管理目录", "add_dir": "添加目录",
                "add_files": "添加文件", "save_tags": "保存标签", "clear_tags": "清除标签",
                "undo": "撤销", "select_all": "全选", "deselect": "取消选定", "refresh": "刷新",
                "write_cover": "写入封面", "add_lyrics": "下载歌词", "combo_tags": "组合标签编辑",
                "one_click": "一键补全元数据", "extract_cover": "提取封面",
                "remove_rows": "从列表移除", "clear_list": "清空列表", "exit": "退出",
                "settings": "选项 / 设置...", "toggle_left": "显示 / 隐藏标签面板",
                "toggle_log": "显示处理日志", "help": "使用说明", "contact_email": "有问题？请发邮件",
                "check_update": "检查更新", "about": "关于 Zero Auto Tagger",
                "batch_selected": "完整流程处理选中歌曲",
            }.get(key, act.text())
            act.setText(_L(raw))
            act.setToolTip(_L(raw))
        self.actions["contact_email"].setToolTip(f"{_L('复制作者邮箱：')}{AUTHOR_EMAIL}")
        self.act_source_settings.setText(_L("标签源设置..."))
        self.log_dock.setWindowTitle(_L("处理日志"))
        # 表头
        for i, (_, title) in enumerate(COLUMNS):
            self.table.setHorizontalHeaderItem(i, QTableWidgetItem(_L(title)))
        # 左侧文字
        self.lbl_panel_title.setText(_L("歌曲信息"))
        self.left_cover_btn.setText(_L("写入封面"))
        self.lbl_lyric_title.setText(_L("歌词预览"))
        self.lyric_preview.setPlaceholderText(_L("选中歌曲后显示 LRC 歌词预览"))
        for key, lb in self.field_labels.items():
            lb.setText(_L(FIELD_LABELS[key]))
        self.stop_btn.setText(_L("停止"))
        if not self.rows:
            self.status_label.setText(_L("就绪"))
        self.cover_label.setText(_L("无封面"))
        self.lbl_lyric_info.setText(_L("—"))
        self._on_selection_changed()

    def _set_language(self, code: str) -> None:
        if code == self.settings.language:
            return
        self.settings.language = code
        save_settings(self.settings)
        set_language(code)
        self._retranslate()
        self._log(f"[i] 界面语言已切换为 {code}")

    # ------------------------------------------------------------------ 启动加载
    def _startup_load(self) -> None:
        s = self.settings
        candidates = [s.last_work_dir] + list(s.active_dirs) + list(s.work_dirs)
        chosen = ""
        for c in candidates:
            if c and Path(c).is_dir():
                chosen = c
                break
        if chosen:
            self._set_work_dir(chosen, save=False, quiet=True)
        else:
            self.status_label.setText(L("就绪：请点击“改变工作目录”或“添加目录”加载音乐"))

    # ------------------------------------------------------------------ 目录与文件
    def _set_work_dir(self, directory: str, save: bool = True, quiet: bool = False) -> None:
        d = str(Path(directory))
        if not Path(d).is_dir():
            if not quiet:
                QMessageBox.warning(self, "Zero Auto Tagger", L("目录不存在：") + d)
            return
        s = self.settings
        if d not in s.work_dirs:
            s.work_dirs.append(d)
        s.active_dirs = [d]
        s.last_work_dir = d
        if save:
            save_settings(s)
        self._log(f"[i] 工作目录：{d}")
        self._load_dir_files(d)

    def _load_dir_files(self, directory: str) -> None:
        self._clear_worker_guard()
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            files = eng.scan_files([directory], self.settings.recursive)
        finally:
            QApplication.restoreOverrideCursor()
        self._load_paths(files, clear=True)
        if not files:
            self.status_label.setText(L("该目录下没有找到支持的音频文件：") + directory)

    def _change_work_dir(self) -> None:
        start = self.settings.last_work_dir or str(Path.home())
        d = QFileDialog.getExistingDirectory(self, L("改变工作目录"), start)
        if d:
            self._set_work_dir(d, save=True)

    def _add_dir(self) -> None:
        start = self.settings.last_work_dir or str(Path.home())
        d = QFileDialog.getExistingDirectory(self, L("添加目录"), start)
        if d:
            self._set_work_dir(d, save=True)

    def _manage_dirs(self) -> None:
        dlg = DirManagerDialog(list(self.settings.work_dirs), list(self.settings.active_dirs), self)
        if dlg.exec() == QDialog.Accepted:
            self.settings.work_dirs = dlg.dirs()
            if self.settings.last_work_dir not in self.settings.work_dirs:
                self.settings.last_work_dir = ""
            self.settings.active_dirs = [x for x in self.settings.active_dirs if x in self.settings.work_dirs]
            save_settings(self.settings)
            if dlg.chosen:
                self._set_work_dir(dlg.chosen, save=True)
        else:
            # 关闭时也保存列表的增删
            self.settings.work_dirs = dlg.dirs()
            save_settings(self.settings)

    def _add_files(self) -> None:
        filt = "音频文件 (" + " ".join("*" + e for e in sorted(SUPPORTED_EXTS)) + ");;所有文件 (*)"
        paths, _ = QFileDialog.getOpenFileNames(self, L("添加文件"), self.settings.last_work_dir or str(Path.home()), filt)
        if paths:
            self._load_paths(paths, clear=False)

    def _load_paths(self, paths: list[str], clear: bool = False) -> None:
        if self._busy:
            return
        self.table.blockSignals(True)
        if clear:
            self.rows.clear()
            self._uid_map.clear()
            self._paths_index.clear()
            self._undo.clear()
            self.table.setRowCount(0)
        added = 0
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            for i, p in enumerate(paths):
                pp = str(Path(p))
                key = os.path.normcase(os.path.abspath(pp))
                if key in self._paths_index:
                    continue
                try:
                    track = read_track(pp)
                except Exception as exc:  # noqa: BLE001
                    self._log(f"[!] 读取失败 {pp}: {exc}")
                    continue
                meta = {k: str(getattr(track, k, "") or "") for k in EDIT_FIELDS}
                lrc = eng.find_existing_lrc(pp, self.settings)
                has_lrc = bool(lrc and lrc.exists() and lrc.stat().st_size > 0)
                row = {
                    "uid": self._uid_counter, "path": pp, "track": track,
                    "meta": meta, "saved_meta": copy.deepcopy(meta),
                    "cover_bytes": b"", "cover_checked": False, "cover_from": "",
                    "cover_path": "", "lyric_text": "", "lyric_loaded": False,
                    "lyric_path": str(lrc) if has_lrc else "", "lyric_source": "",
                    "status": "待处理", "message": "", "source": "", "score": 0.0,
                    "dirty": False,
                }
                self._uid_counter += 1
                self.rows.append(row)
                self._uid_map[row["uid"]] = row
                self._paths_index.add(key)
                r = len(self.rows) - 1
                self.table.insertRow(r)
                self._fill_row(r)
                added += 1
                if i % 30 == 29:
                    QApplication.processEvents()
        finally:
            QApplication.restoreOverrideCursor()
        self.table.blockSignals(False)
        self._log(f"[i] 已加载 {added} 首歌曲（列表共 {len(self.rows)} 首）")
        self.status_label.setText(L("已加载 %d 首歌曲" % len(self.rows)))
        self._on_selection_changed()
        self._update_actions()

    def _remove_selected(self) -> None:
        if self._busy:
            return
        rows = self._selected_rows()
        if not rows:
            return
        uids = {r["uid"] for r in rows}
        for r in rows:
            self._paths_index.discard(os.path.normcase(os.path.abspath(r["path"])))
        self.rows = [r for r in self.rows if r["uid"] not in uids]
        for u in uids:
            self._uid_map.pop(u, None)
        self._undo = [u for u in self._undo if not (set(u["snap"].keys()) & uids)]
        self._reload_table()
        self._update_actions()

    def _clear_list(self) -> None:
        if self._busy or not self.rows:
            return
        self.rows.clear()
        self._uid_map.clear()
        self._paths_index.clear()
        self._undo.clear()
        self.table.setRowCount(0)
        self._populate_fields(None)
        self.status_label.setText(L("列表已清空"))

    def _refresh(self) -> None:
        if self._busy:
            return
        rows = self._selected_rows()
        if rows:
            for r in rows:
                key = os.path.normcase(os.path.abspath(r["path"]))
                if not Path(r["path"]).exists():
                    r["path"] = r["path"]
                try:
                    t = read_track(r["path"])
                    r["track"] = t
                    r["meta"] = {k: str(getattr(t, k, "") or "") for k in EDIT_FIELDS}
                    r["saved_meta"] = copy.deepcopy(r["meta"])
                    r["dirty"] = False
                    r["cover_checked"] = False
                    r["cover_bytes"] = b""
                    r["lyric_loaded"] = False
                    r["lyric_text"] = ""
                    lrc = eng.find_existing_lrc(r["path"], self.settings)
                    r["lyric_path"] = str(lrc) if lrc else ""
                    if r["status"] in ("已保存", "已清除", "已修改"):
                        r["status"] = "待处理"
                    self._fill_row(self._row_index(r["uid"]))
                except Exception as exc:  # noqa: BLE001
                    r["status"] = "读取失败"
                    r["message"] = str(exc)
                    self._fill_row(self._row_index(r["uid"]))
            self._undo.clear()
            self._on_selection_changed()
            self.status_label.setText(L("已刷新选中歌曲"))
        else:
            d = self.settings.last_work_dir
            if d and Path(d).is_dir():
                self._load_dir_files(d)
            else:
                self._log("[i] 刷新：没有可刷新的目录或选中歌曲")

    def _toggle_left(self, checked: bool) -> None:
        self.left_panel.setVisible(checked)

    def _toggle_log(self, checked: bool) -> None:
        self.log_dock.setVisible(checked)

    def _log_dock_visibility(self, visible: bool) -> None:
        if hasattr(self, "actions") and "toggle_log" in self.actions:
            self.actions["toggle_log"].setChecked(visible)

    # ------------------------------------------------------------------ 表格
    def _row_index(self, uid: int) -> int:
        for i, r in enumerate(self.rows):
            if r["uid"] == uid:
                return i
        return -1

    def _reload_table(self) -> None:
        self.table.setRowCount(0)
        self.table.setRowCount(len(self.rows))
        for i in range(len(self.rows)):
            self._fill_row(i)
        self._on_selection_changed()
        self._update_actions()

    def _fill_row(self, r: int) -> None:
        if r < 0 or r >= len(self.rows):
            return
        row = self.rows[r]
        track = row["track"]
        meta = row["meta"]
        status = "已修改" if row["dirty"] else row["status"]
        vals = [
            status,
            Path(row["path"]).name,
            meta.get("title", ""),
            meta.get("artist", ""),
            meta.get("album", ""),
            meta.get("year", ""),
            meta.get("track", ""),
            meta.get("disc", ""),
            meta.get("genre", ""),
            "✓" if (row.get("cover_bytes") or row.get("cover_path")) else "—",
            "✓" if row.get("lyric_path") else "—",
            row.get("source", ""),
            format_duration(track.duration) if track.duration else "",
            human_size(track.size) if track.size else "",
        ]
        color = {
            "完成": "#1a7f37", "部分完成": "#9a6700", "未匹配": "#b02020",
            "失败": "#b02020", "已修改": "#0b5fa5", "已保存": "#1a7f37",
            "已清除": "#9a6700", "处理中…": "#0b5fa5", "排队中…": "#666666",
            "读取失败": "#b02020", "已提取": "#1a7f37",
        }.get(status)
        tip = row.get("message", "") or ""
        if row.get("lyric_path"):
            tip = (tip + "\n" if tip else "") + "LRC: " + row["lyric_path"]
        if row.get("cover_path"):
            tip = (tip + "\n" if tip else "") + "封面: " + row["cover_path"]
        for c, text in enumerate(vals):
            item = self.table.item(r, c)
            if item is None:
                item = QTableWidgetItem()
                self.table.setItem(r, c, item)
            item.setText(str(text))
            item.setToolTip(tip)
            if c == 0:
                item.setForeground(QBrush(QColor(color or "#333333")))
                if color:
                    f = item.font()
                    f.setBold(status in ("处理中…", "已修改", "完成", "失败", "部分完成"))
                    item.setFont(f)
            if c in (6, 7, 9, 10, 12, 13):
                item.setTextAlignment(Qt.AlignCenter)

    def _selected_rows(self) -> list[dict]:
        try:
            idxs = self.table.selectionModel().selectedRows()
        except Exception:  # noqa: BLE001
            return []
        out = []
        for idx in sorted(idxs, key=lambda x: x.row()):
            r = idx.row()
            if 0 <= r < len(self.rows):
                out.append(self.rows[r])
        return out

    def _select_all(self) -> None:
        if self.rows and not self._busy:
            self.table.selectAll()

    def _deselect_all(self) -> None:
        if not self._busy:
            self.table.clearSelection()

    def _on_selection_changed(self) -> None:
        rows = self._selected_rows()
        sig = tuple(r["uid"] for r in rows)
        if sig == self._selected_uid_sig:
            return
        self._selected_uid_sig = sig
        self._populate_fields(rows[0] if rows else None, len(rows))
        self._update_actions()

    def _populate_fields(self, row: dict | None, count: int = 0) -> None:
        self._loading_fields = True
        try:
            if row is None:
                self.lbl_sel_info.setText(L("未选中"))
                self.cover_label.clear()
                self.cover_label.setText(L("无封面"))
                self.lbl_cover_info.setText(L("封面") + "\n—")
                for k, ed in self.field_edits.items():
                    ed.setText("")
                    ed.setEnabled(False)
                self.lyric_preview.setPlainText("")
                self.lbl_lyric_info.setText("—")
                return
            self.lbl_sel_info.setText(L("已选 %d 首" % count) if count > 1 else Path(row["path"]).name)
            for k, ed in self.field_edits.items():
                ed.setEnabled(not self._busy)
                ed.setText(str(row["meta"].get(k, "")))
            if count > 1:
                for ed in self.field_edits.values():
                    ed.setToolTip(L("修改会同时应用到选中的 %d 首歌曲" % count))
            # 封面
            if not row.get("cover_checked"):
                row["cover_checked"] = True
                try:
                    data = __import__("autotagger.tagwriter", fromlist=["read_embedded_cover"]).read_embedded_cover(row["path"])
                    if data:
                        row["cover_bytes"] = data
                        row["cover_from"] = row.get("cover_from") or "内嵌封面"
                except Exception:  # noqa: BLE001
                    pass
            data = row.get("cover_bytes") or b""
            if data:
                from PySide6.QtGui import QPixmap
                pm = QPixmap()
                pm.loadFromData(data)
                if not pm.isNull():
                    self.cover_label.setText("")
                    side = max(64, min(self.cover_label.width(), self.cover_label.height()) - 4)
                    self.cover_label.setPixmap(pm.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                else:
                    self.cover_label.clear()
                    self.cover_label.setText(L("封面无法预览"))
                kb = max(1, int(round(len(data) / 1024.0)))
                self.lbl_cover_info.setText(f"{L('封面')} · {kb} KB\n{row.get('cover_from') or '—'}")
            else:
                self.cover_label.clear()
                self.cover_label.setText(L("无封面"))
                self.lbl_cover_info.setText(L("封面") + "\n—")
            # 歌词
            if row.get("lyric_path") and not row.get("lyric_loaded"):
                row["lyric_loaded"] = True
                try:
                    from .lyrics import read_lyric_file
                    row["lyric_text"] = read_lyric_file(row["lyric_path"])
                except Exception:  # noqa: BLE001
                    pass
            self.lyric_preview.setPlainText(row.get("lyric_text") or "")
            if row.get("lyric_path"):
                extra = f" · {row['lyric_source']}" if row.get("lyric_source") else ""
                self.lbl_lyric_info.setText(Path(row["lyric_path"]).name + extra)
            else:
                self.lbl_lyric_info.setText(L("无歌词文件"))
        finally:
            self._loading_fields = False

    def _on_field_edited(self, key: str, text: str) -> None:
        if self._loading_fields or self._busy:
            return
        rows = self._selected_rows()
        if not rows:
            return
        if all(r["meta"].get(key, "") == text for r in rows):
            return
        uids = tuple(r["uid"] for r in rows)
        self._push_undo(rows, L("修改") + FIELD_LABELS[key], coalesce=("field", key, uids))
        for r in rows:
            r["meta"][key] = text
            self._recalc_dirty(r)
            idx = self._row_index(r["uid"])
            if idx >= 0:
                self._fill_row(idx)
        self._update_actions()

    def _recalc_dirty(self, row: dict) -> None:
        row["dirty"] = row["meta"] != row["saved_meta"]

    # ------------------------------------------------------------------ 撤销
    def _push_undo(self, rows: list[dict], label: str, coalesce=None) -> None:
        if coalesce is not None and self._undo and self._undo[-1].get("coalesce") == coalesce:
            return
        snap = {r["uid"]: copy.deepcopy(r["meta"]) for r in rows}
        self._undo.append({"label": label, "snap": snap, "coalesce": coalesce})
        if len(self._undo) > 80:
            self._undo.pop(0)
        self._update_actions()

    def _undo_last(self) -> None:
        if self._busy or not self._undo:
            return
        act = self._undo.pop()
        for uid, old in act["snap"].items():
            row = self._uid_map.get(uid)
            if row is not None:
                row["meta"] = copy.deepcopy(old)
                self._recalc_dirty(row)
                idx = self._row_index(uid)
                if idx >= 0:
                    self._fill_row(idx)
        self._log(f"[i] 已撤销：{act['label']}")
        self._selected_uid_sig = ()
        self._on_selection_changed()
        self._update_actions()

    # ------------------------------------------------------------------ 保存 / 清除 / 组合标签
    def _save_tags(self) -> None:
        if self._busy:
            return
        rows = self._selected_rows()
        if not rows:
            return
        from . import tagwriter
        s = self.settings
        ok = fail = 0
        errors: list[str] = []
        for r in rows:
            path = r["path"]
            meta = {k: r["meta"].get(k, "") for k in EDIT_FIELDS}
            lyric_text = r.get("lyric_text") or ""
            if lyric_text:
                meta["lyrics"] = lyric_text
            try:
                tagwriter.write_tags(path, meta, r.get("cover_bytes") or b"", s.id3_plan)
            except Exception as exc:  # noqa: BLE001
                fail += 1
                errors.append(f"{Path(path).name}: {exc}")
                continue
            # 统一收尾：重命名/按歌手专辑整理 + LRC 跟随歌曲 + picture 封面
            try:
                want_lrc = bool(lyric_text)
                allow_over = bool(s.overwrite_lyrics_file and s.lyric_overwrite)
                fin = eng.finalize_track_files(
                    path, meta, s,
                    cover_bytes=r.get("cover_bytes") or b"",
                    lyric_text=lyric_text if want_lrc else "",
                    write_lyric=want_lrc,
                    allow_overwrite_lyric=allow_over,
                    log=self._log,
                )
                new_path = fin.get("path") or path
                if new_path and os.path.normcase(os.path.abspath(new_path)) != os.path.normcase(os.path.abspath(path)):
                    self._paths_index.discard(os.path.normcase(os.path.abspath(path)))
                    self._paths_index.add(os.path.normcase(os.path.abspath(new_path)))
                    r["path"] = new_path
                    r["track"].path = new_path
                    r["track"].name = Path(new_path).name
                    path = new_path
                for k in EDIT_FIELDS:
                    setattr(r["track"], k, meta.get(k, ""))
                if fin.get("lyric_path"):
                    r["lyric_path"] = fin["lyric_path"]
                if fin.get("cover_path"):
                    r["cover_path"] = fin["cover_path"]
                if fin.get("renamed_from") and fin.get("renamed_to"):
                    oldp, newp = Path(fin["renamed_from"]), Path(fin["renamed_to"])
                    if oldp.parent != newp.parent:
                        r["message"] = f"已整理：{oldp.name} → {newp.parent.name}/{newp.name}"
                    else:
                        r["message"] = f"已重命名：{oldp.name} → {newp.name}"
            except Exception as exc:  # noqa: BLE001
                self._log(f"  ! 收尾保存失败: {type(exc).__name__}: {exc}")
            r["saved_meta"] = copy.deepcopy(r["meta"])
            r["dirty"] = False
            r["status"] = "已保存"
            idx = self._row_index(r["uid"])
            if idx >= 0:
                self._fill_row(idx)
            ok += 1
        if ok:
            self._log(f"[i] 已保存选中的 {ok} 首歌曲标签")
            self.status_label.setText(L("已保存 %d 首歌曲的标签" % ok))
        if fail:
            QMessageBox.warning(self, L("保存标签"), L("部分歌曲保存失败：") + "\n" + "\n".join(errors[:8]))
        self._undo.clear()
        self._on_selection_changed()
        self._update_actions()

    def _clear_tags(self) -> None:
        if self._busy:
            return
        rows = self._selected_rows()
        if not rows:
            return
        if QMessageBox.question(
                self, L("清除标签"),
                L("确定清除选中的 %d 首歌曲的内嵌标签和封面吗？\n（音频文件保留，已下载的 .lrc 歌词文件不会删除）" % len(rows)),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        from . import tagwriter
        self._push_undo(rows, L("清除标签"))
        ok = 0
        errors = []
        for r in rows:
            try:
                tagwriter.clear_tags(r["path"], self.settings.id3_plan)
                for k in EDIT_FIELDS:
                    r["meta"][k] = ""
                r["saved_meta"] = copy.deepcopy(r["meta"])
                r["dirty"] = False
                r["cover_bytes"] = b""
                r["cover_checked"] = False
                r["cover_from"] = ""
                r["cover_path"] = ""
                r["source"] = ""
                r["score"] = 0.0
                r["status"] = "已清除"
                r["message"] = ""
                r["track"].has_tags = False
                idx = self._row_index(r["uid"])
                if idx >= 0:
                    self._fill_row(idx)
                ok += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{Path(r['path']).name}: {exc}")
        self._log(f"[i] 已清除 {ok} 首歌曲的标签")
        if errors:
            QMessageBox.warning(self, L("清除标签"), L("部分歌曲清除失败：") + "\n" + "\n".join(errors[:8]))
        self.status_label.setText(L("已清除 %d 首歌曲的标签" % ok))
        self._selected_uid_sig = ()
        self._on_selection_changed()
        self._update_actions()

    def _combo_tags(self) -> None:
        if self._busy:
            return
        rows = self._selected_rows()
        if not rows:
            return
        dlg = BatchEditDialog(len(rows), rows[0]["meta"], self)
        if dlg.exec() != QDialog.Accepted:
            return
        values = dlg.values
        if not values:
            return
        self._push_undo(rows, L("组合标签编辑"))
        n = 0
        for r in rows:
            for k, v in values.items():
                r["meta"][k] = v
                n += 1
            self._recalc_dirty(r)
            idx = self._row_index(r["uid"])
            if idx >= 0:
                self._fill_row(idx)
        self._log(f"[i] 组合标签：已修改选中的 {len(rows)} 首歌曲（{len(values)} 项）")
        self.status_label.setText(L("已修改 %d 首歌曲，点击“保存标签”写入文件" % len(rows)))
        self._selected_uid_sig = ()
        self._on_selection_changed()
        self._update_actions()

    # ------------------------------------------------------------------ 处理任务
    def _run_jobs(self, rows: list[dict], mode: str, title: str) -> None:
        if self._busy or not rows:
            return
        s = copy.deepcopy(self.settings)
        if mode == "cover":
            s.embed_cover = True
            s.write_tags = True
        elif mode == "lyrics":
            s.lyrics_enabled = True
        jobs = []
        for r in rows:
            extra = (r.get("cover_bytes") or b"") if mode == "extract" else b""
            jobs.append((r["uid"], r["path"], extra))
            r["status"] = "排队中…"
            r["message"] = ""
            idx = self._row_index(r["uid"])
            if idx >= 0:
                self._fill_row(idx)
        self._worker_mode = mode
        self.worker = TagWorker(jobs, s, mode, self)
        self.worker.signals.row_done.connect(self._on_row_done)
        self.worker.signals.log.connect(self._log)
        self.worker.signals.progress.connect(self._on_worker_progress)
        self.worker.signals.done.connect(self._on_worker_done)
        self._busy = True
        self._total_jobs = len(jobs)
        self._done_jobs = 0
        self._ok_jobs = 0
        self._fail_jobs = 0
        self._job_started = time.time()
        self.progress.setRange(0, len(jobs))
        self.progress.setValue(0)
        self.progress.show()
        self.progress_text.setText(f"0 / {len(jobs)}")
        self.stop_btn.show()
        self.stop_btn.setEnabled(True)
        self.status_label.setText(L("正在处理：") + title)
        self._log(f"\n[*] {title}（共 {len(jobs)} 首）")
        self._on_selection_changed()
        self._update_actions()
        self.worker.start()

    def _on_worker_progress(self, cur: int, total: int) -> None:
        self.progress.setValue(cur - 1 if cur > 0 else 0)
        self.progress_text.setText(f"{cur - 1} / {total}")

    def _on_row_done(self, uid: int, res: dict) -> None:
        row = self._uid_map.get(uid)
        self._done_jobs += 1
        self.progress.setValue(self._done_jobs)
        self.progress_text.setText(f"{self._done_jobs} / {self._total_jobs}")
        if row is None:
            return
        mode = getattr(self, "_worker_mode", "full")
        # 路径变化（重命名）
        new_path = res.get("path") or row["path"]
        if new_path and os.path.normcase(os.path.abspath(new_path)) != os.path.normcase(os.path.abspath(row["path"])):
            self._paths_index.discard(os.path.normcase(os.path.abspath(row["path"])))
            self._paths_index.add(os.path.normcase(os.path.abspath(new_path)))
            row["path"] = new_path
            row["track"].path = new_path
            row["track"].name = Path(new_path).name
        # 元数据
        rmeta = res.get("meta") or {}
        if rmeta:
            for k in EDIT_FIELDS:
                if k in rmeta and rmeta[k] is not None:
                    row["meta"][k] = str(rmeta[k])
            row["saved_meta"] = copy.deepcopy(row["meta"])
            row["dirty"] = False
            for k in EDIT_FIELDS:
                try:
                    setattr(row["track"], k, row["meta"].get(k, ""))
                except Exception:  # noqa: BLE001
                    pass
        # 封面
        if res.get("cover_bytes"):
            row["cover_bytes"] = res["cover_bytes"]
            row["cover_checked"] = True
            row["cover_from"] = res.get("cover_from") or row.get("cover_from") or ""
        if res.get("cover_path"):
            row["cover_path"] = res["cover_path"]
        # 歌词
        if res.get("lyric_preview") is not None and (res.get("lyric") or res.get("lyric_preview")):
            row["lyric_text"] = res.get("lyric_preview") or ""
            row["lyric_loaded"] = True
        if res.get("lyric_path"):
            row["lyric_path"] = res["lyric_path"]
        if res.get("lyric_source"):
            row["lyric_source"] = res["lyric_source"]
        if res.get("renamed_to") and res.get("renamed_from"):
            oldp, newp = Path(res["renamed_from"]), Path(res["renamed_to"])
            if oldp.parent != newp.parent:
                row["message"] = f"已整理：{oldp.name} → {newp.parent.name}/{newp.name}"
            else:
                row["message"] = f"已重命名：{oldp.name} → {newp.name}"
        else:
            row["message"] = res.get("message") or row.get("message", "")
        if res.get("source"):
            row["source"] = res["source"]
        if res.get("score"):
            row["score"] = res["score"]
        if mode == "extract" and res.get("ok"):
            row["status"] = "已提取"
            row["message"] = "已提取封面：" + str(res.get("cover_path") or "")
        else:
            row["status"] = res.get("status") or row["status"]
        row["result"] = res
        if res.get("ok") or row["status"] in ("完成", "已提取"):
            self._ok_jobs += 1
        else:
            self._fail_jobs += 1
        idx = self._row_index(uid)
        if idx >= 0:
            self._fill_row(idx)
        # 如果该行被选中，刷新左面板（只在当前选中时）
        if uid in self._selected_uid_sig:
            first = self._selected_rows()
            if first:
                self._loading_fields = True
                try:
                    for k, ed in self.field_edits.items():
                        ed.setText(str(first[0]["meta"].get(k, "")))
                finally:
                    self._loading_fields = False
                self._populate_fields(first[0], len(first))

    def _on_worker_done(self) -> None:
        self._busy = False
        w = self.worker
        self.worker = None
        if w is not None:
            w.wait(2000)
        self.progress.hide()
        self.progress_text.setText("")
        self.stop_btn.hide()
        elapsed = time.time() - self._job_started
        msg = L("处理完成：成功 %d 首，未完全成功 %d 首，用时 %.1f 秒" % (self._ok_jobs, self._fail_jobs, elapsed))
        self.status_label.setText(msg)
        self._log("[*] " + msg)
        self._selected_uid_sig = ()
        rows = self._selected_rows()
        self._populate_fields(rows[0] if rows else None, len(rows))
        self._update_actions()
        # 有失败项时，不弹窗打断，只在状态栏和日志提示

    def _stop_worker(self) -> None:
        if self.worker is not None:
            self.worker.stop()
            self.stop_btn.setEnabled(False)
            self.status_label.setText(L("正在停止（等待当前歌曲处理完成）..."))

    def _clear_worker_guard(self) -> None:
        # 加载新目录前如果还有任务，先请求停止（正常情况下按钮已禁用）
        if self.worker is not None:
            self.worker.stop()
            self.worker.wait(1500)

    def _write_cover(self) -> None:
        self._run_jobs(self._selected_rows(), "cover", L("写入封面"))

    def _add_lyrics(self) -> None:
        self._run_jobs(self._selected_rows(), "lyrics", L("下载歌词"))

    def _extract_cover(self) -> None:
        self._run_jobs(self._selected_rows(), "extract", L("提取封面到 picture 文件夹"))

    def _one_click(self) -> None:
        if not self.rows:
            return
        self._run_jobs(list(self.rows), "full", L("一键补全元数据（全部歌曲）"))

    def _run_full_selected(self) -> None:
        rows = self._selected_rows()
        if rows:
            self._run_jobs(rows, "full", L("完整流程处理选中歌曲"))

    # ------------------------------------------------------------------ 设置 / 语言 / 帮助
    def _open_settings(self, initial_page: int = 0) -> None:
        from .ui_settings import SettingsDialog
        dlg = SettingsDialog(self.settings, self, initial_page=initial_page)
        if dlg.exec() == QDialog.Accepted:
            self.settings = dlg.settings
            save_settings(self.settings)
            set_language(self.settings.language)
            # 同步语言勾选
            if self.settings.language in self.lang_actions:
                self.lang_actions[self.settings.language].setChecked(True)
            self._sync_source_actions()
            self._retranslate()
            self._log("[i] 设置已保存")
            self.status_label.setText(L("设置已保存"))

    def _sync_source_actions(self) -> None:
        for sid, act in self.source_actions.items():
            if sid == "lrclib":
                act.setChecked(bool(self.settings.lyric_sources.get("lrclib", True)))
            else:
                act.setChecked(bool(self.settings.sources_enabled.get(sid, False)))

    def _toggle_source(self, sid: str, checked: bool) -> None:
        if sid == "lrclib":
            self.settings.lyric_sources["lrclib"] = checked
        else:
            self.settings.sources_enabled[sid] = checked
            if checked and self.settings.unified_source == sid:
                pass
        save_settings(self.settings)
        self._log(f"[i] 标签源 {SOURCE_NAMES.get(sid, 'LRCLIB')}：{'启用' if checked else '停用'}")

    def _show_help(self) -> None:
        readme = None
        for base in _resource_dirs():
            candidate = base / "README.md"
            if candidate.exists():
                readme = candidate
                break
        if readme is not None:
            if sys.platform.startswith("win"):
                try:
                    os.startfile(str(readme))  # noqa: S606
                    return
                except Exception:  # noqa: BLE001
                    pass
            elif sys.platform == "darwin":
                # 先按系统默认程序打开；没有 .md 默认程序时退回 TextEdit。
                for open_args in (["/usr/bin/open", str(readme)], ["/usr/bin/open", "-e", str(readme)]):
                    try:
                        if subprocess.run(open_args, check=False).returncode == 0:
                            return
                    except Exception:  # noqa: BLE001
                        pass
            try:
                if QDesktopServices.openUrl(QUrl.fromLocalFile(str(readme))):
                    return
            except Exception:  # noqa: BLE001
                pass
        QMessageBox.information(self, L("使用说明"),
                                L("请查看软件目录下的 README.md，了解完整使用说明。"))

    def _show_contact_email(self) -> None:
        try:
            QApplication.clipboard().setText(AUTHOR_EMAIL)
        except Exception:  # noqa: BLE001
            pass
        QMessageBox.information(
            self, L("联系作者"),
            f"{L('有问题或建议？欢迎发邮件联系：')}\n\n{AUTHOR_EMAIL}\n\n{L('邮箱地址已复制到剪贴板。')}"
        )

    def _show_about(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(L("关于 Zero Auto Tagger"))
        box.setIconPixmap(icons.app_pixmap(112))
        box.setText(f"<b>Zero Auto Tagger v{APP_VERSION} · 音乐元数据工坊</b>")
        if is_mobile() or is_android():
            support_line = L("支持系统：Android（手机横竖屏自适应），提供 APK 运行版。")
            update_line = L("自动更新：启动时自动检查 Gitee 与 GitHub（Gitee 优先），发现新版本时提示版本号与更新内容，并前往发布页下载最新 APK。")
        else:
            support_line = L("支持系统：Windows 10 / 11（x64），提供便携版与安装版。")
            update_line = L("自动更新：启动时自动检查 Gitee 与 GitHub（Gitee 优先），发现新版本时弹窗显示版本号与更新内容；便携版自动保存到当前软件所在文件夹（软件名+版本号），安装版自动覆盖安装并重启。")
        info = L(
            "多源音乐元数据刮削与标签编辑工具。\n\n"
            "软件图标：保留经典音乐图标——蓝色圆角方块为底，白色音符与绿色对勾，底部加入“zero auto TAGGER”品牌小字，"
            "象征“把每首歌的音乐信息核对完整”。工具栏图标采用统一的线性扁平风格：蓝色主线条、绿色/橙色功能强调色，禁用时自动灰显。\n\n"
            "技术栈：Python + PySide6（Qt 6 原生 C++ 界面库的官方绑定）+ mutagen。\n")
        info += support_line + "\n" + update_line + "\n\n"
        box.setInformativeText(info + f"{L('作者邮箱：')}{AUTHOR_EMAIL}")
        box.exec()

    # ------------------------------------------------------------------ 自动更新
    def _check_updates_manual(self) -> None:
        self._check_updates(silent=False)

    def _check_updates(self, silent: bool = False) -> None:
        if self._update_worker is not None and self._update_worker.isRunning():
            if not silent:
                self.status_label.setText("正在检查更新...")
            return
        self._update_silent = silent
        self._update_worker = UpdateWorker(APP_VERSION, self, download=False)
        self._update_worker.progress.connect(self._on_update_progress)
        self._update_worker.done.connect(self._on_update_done)
        if not silent:
            self.status_label.setText("正在检查更新...")
        self._log("[*] 正在检查更新（Gitee 优先，失败时回退 GitHub）...")
        self._update_worker.start()

    def _on_update_progress(self, done: int, total: int, source: str) -> None:
        if total > 0:
            pct = max(0, min(100, int(done * 100 / total)))
            self.status_label.setText(f"正在从 {source} 下载更新 {pct}%")
            self.progress_text.setText(f"下载更新 {pct}%")
        else:
            self.status_label.setText(f"正在从 {source} 下载更新...")
            self.progress_text.setText("下载更新...")

    def _on_update_done(self, result: dict) -> None:
        status = result.get("status")
        if status == "none":
            self.status_label.setText(f"已是最新版本 v{APP_VERSION}")
            self.progress_text.setText("")
            self._log(f"[*] 当前已是最新版本 v{APP_VERSION}")
            if not self._update_silent:
                QMessageBox.information(self, "检查更新", f"当前已是最新版本 v{APP_VERSION}。")
            else:
                QTimer.singleShot(4000, self._reset_update_status)
            return
        if status == "found":
            info = result["info"]
            self.status_label.setText(f"发现新版本 v{info.version}")
            self._log(f"[*] 发现新版本 v{info.version}（{info.source_name}）")
            self._prompt_update(info)
            return
        if status == "ready":
            info = result["info"]
            downloaded = result["downloaded"]
            if info.mode == "portable":
                # 便携版：新版本已下载到当前软件所在文件夹（软件名-v版本号.exe），保留原文件不覆盖。
                self._log(f"[*] 新版本 v{info.version} 已从 {downloaded.source_name} 下载完成：{downloaded.path}")
                self.status_label.setText(f"新版本 v{info.version} 已下载")
                self.progress_text.setText("")
                QTimer.singleShot(6000, self._reset_update_status)
                self._notify_portable_downloaded(downloaded)
                return
            self._log(f"[*] 更新 v{info.version} 已从 {downloaded.source_name} 下载完成，正在自动安装并重启...")
            self.status_label.setText(f"正在安装更新 v{info.version}...")
            if self._busy:
                self.status_label.setText(f"更新 v{info.version} 已下载，请完成当前任务后重启安装")
                QMessageBox.information(self, "更新已下载", f"新版本 v{info.version} 已下载。请完成当前任务后退出并重新打开软件以完成更新。")
                return
            try:
                save_settings(self.settings)
                updater.apply_update(downloaded)
            except Exception as exc:  # noqa: BLE001
                self._log(f"[!] 自动安装更新失败：{exc}")
                self.status_label.setText("自动更新失败")
                self.progress_text.setText("")
                QMessageBox.warning(
                    self, "自动更新失败",
                    f"自动安装更新失败：{exc}\n请前往发布页手动下载：\n"
                    f"{info.page_url or updater.offer_manual_download_url(info)}",
                )
                return
            QTimer.singleShot(700, QApplication.quit)
            return
        msg = result.get("message") or "未知错误"
        self._log(f"[!] 检查更新失败：{msg}")
        self.progress_text.setText("")
        if self._update_silent:
            self.status_label.setText("检查更新失败，稍后可手动重试")
            QTimer.singleShot(5000, self._reset_update_status)
        else:
            self.status_label.setText("检查更新失败")
            QMessageBox.warning(self, "检查更新", "检查更新失败，已尝试 Gitee 与 GitHub。\n" + msg)

    def _notify_portable_downloaded(self, downloaded) -> None:
        """便携版新版本下载完成后的提示：留在当前文件夹，可立即运行或打开所在文件夹。"""
        path = Path(downloaded.path)
        box = QMessageBox(self)
        box.setWindowTitle("更新已下载")
        box.setIcon(QMessageBox.Information)
        box.setText(f"新版本 v{downloaded.info.version} 已下载完成")
        box.setInformativeText(
            f"已保存到当前软件所在文件夹：\n{path}\n\n"
            "文件已按“软件名+版本号”命名，保持原下载路径不变；原软件不会被覆盖。"
        )
        btn_run = box.addButton("立即运行新版本", QMessageBox.AcceptRole)
        btn_folder = box.addButton("打开所在文件夹", QMessageBox.ActionRole)
        box.addButton("稍后", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is btn_run:
            try:
                if sys.platform.startswith("win"):
                    # 必须使用清理过 PyInstaller 临时目录变量的环境启动，避免新版本继承旧 _MEI 目录。
                    updater.launch_executable(path)
                else:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "打开失败", f"无法启动新版本：{exc}\n请手动打开：\n{path}")
        elif box.clickedButton() is btn_folder:
            try:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))
            except Exception:  # noqa: BLE001
                pass

    def _prompt_update(self, info: updater.UpdateInfo) -> None:
        """弹出更新提示框，展示更新日志；用户点击“立即更新”后才开始下载。"""
        dlg = UpdateDialog(info, self)
        if dlg.exec() == QDialog.Accepted:
            self._start_update_download(info)
        else:
            self._log(f"[*] 已暂缓更新 v{info.version}，可随时在“帮助 → 检查更新”中再次查看")
            self.status_label.setText(f"发现新版本 v{info.version}，可在帮助菜单中检查更新")
            self.progress_text.setText("")
            QTimer.singleShot(6000, self._reset_update_status)

    def _start_update_download(self, info: updater.UpdateInfo) -> None:
        if not updater.updates_enabled():
            QMessageBox.information(
                self, "发现新版本",
                f"发现新版本 v{info.version}。\n当前为源码运行模式，请前往发布页下载：\n"
                f"{info.page_url or updater.offer_manual_download_url(info)}",
            )
            return
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        worker = UpdateWorker(APP_VERSION, self, download=True, info=info)
        self._update_worker = worker
        worker.progress.connect(self._on_update_progress)
        worker.done.connect(self._on_update_done)
        self.status_label.setText(f"正在下载更新 v{info.version}...")
        self.progress_text.setText("准备下载更新...")
        self._log(f"[*] 开始从 {info.source_name} 下载更新 v{info.version}（Gitee 优先，失败时回退 GitHub）...")
        worker.start()

    def _reset_update_status(self) -> None:
        if not self._busy and self.status_label.text() != "就绪":
            self.status_label.setText("就绪")

    # ------------------------------------------------------------------ 按钮状态
    def _update_actions(self) -> None:
        if not hasattr(self, "actions"):
            return
        rows_sel = self._selected_rows()
        has_sel = bool(rows_sel)
        has_rows = bool(self.rows)
        idle = not self._busy
        A = self.actions
        for k in ("change_dir", "manage_dirs", "add_dir", "add_files", "refresh", "settings",
                  "one_click", "batch_selected"):
            A[k].setEnabled(idle and (has_rows if k in ("one_click", "batch_selected") else True))
        for k in ("save_tags", "clear_tags", "write_cover", "add_lyrics", "combo_tags", "extract_cover"):
            A[k].setEnabled(idle and has_sel)
        A["undo"].setEnabled(idle and bool(self._undo))
        A["select_all"].setEnabled(idle and has_rows)
        A["deselect"].setEnabled(idle and has_sel)
        A["remove_rows"].setEnabled(idle and has_sel)
        A["clear_list"].setEnabled(idle and has_rows)
        A["toggle_left"].setEnabled(True)
        A["toggle_log"].setEnabled(True)
        self.left_cover_btn.setEnabled(idle and has_sel)
        for ed in self.field_edits.values():
            ed.setEnabled(idle and has_sel)

    def _log(self, msg: str) -> None:
        if not hasattr(self, "log_view"):
            return
        self.log_view.appendPlainText(str(msg))

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.worker is not None:
            if QMessageBox.question(self, "Zero Auto Tagger", L("任务仍在处理中，确定退出吗？"),
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                event.ignore()
                return
            self.worker.stop()
            self.worker.wait(2000)
        save_settings(self.settings)
        super().closeEvent(event)


# ====================================================================== 启动
def launch_gui(argv: list[str]) -> int:
    app = QApplication.instance() or QApplication(argv)
    app.setApplicationName("ZeroAutoTagger")
    app.setApplicationDisplayName("Zero Auto Tagger")
    app.setOrganizationName("ZeroAutoTagger")
    if sys.platform == "darwin":
        # macOS 深色模式下也保持与 Windows 一致的浅色界面
        try:
            app.setStyle("Fusion")
        except Exception:  # noqa: BLE001
            pass
    app.setWindowIcon(icons.app_icon())
    settings = load_settings()
    set_language(settings.language)
    if is_mobile():
        from .mobile_ui import MobileMainWindow
        app.setStyleSheet(theme.MOBILE_STYLESHEET)
        win = MobileMainWindow(settings)
    else:
        win = MainWindow(settings)
    win.show()
    if updater.updates_enabled():
        QTimer.singleShot(1800, lambda: win._check_updates(silent=True))
    # 若命令行带了目录/文件参数，追加加载
    extra = [a for a in argv[1:] if not a.startswith("-")]
    if extra:
        dirs = [a for a in extra if Path(a).is_dir()]
        files = [a for a in extra if Path(a).is_file()]
        if dirs:
            win._set_work_dir(dirs[0], save=True)
        if files:
            win._load_paths(files, clear=not bool(dirs))
    return app.exec()