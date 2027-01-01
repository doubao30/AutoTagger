# -*- coding: utf-8 -*-
"""Zero Auto Tagger Android / 移动端界面适配。

保留 MainWindow 的全部动作与后端功能，把界面重排为适合触控的手机布局：
- 竖屏：歌曲列表 / 歌曲信息 / 处理日志 单页切换，底部导航；
- 横屏：左侧歌曲信息 + 右侧歌曲列表双栏，底部精简导航；
- 顶部渐变标题栏 + 可横向滑动的快捷动作胶囊 + 底部导航；
- 切换页面淡入动画、弹层淡入动画；
- 自带的触控文件浏览器，直接浏览手机存储中的音乐目录与音频文件。
"""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QFormLayout, QFrame,
    QGraphicsOpacityEffect, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QScroller, QSizePolicy, QSplitter, QStackedWidget, QVBoxLayout,
    QWidget,
)

from . import icons, theme
from .i18n import L
from .ui_main import MainWindow
from .models import APP_TITLE, APP_VERSION, AUTHOR_EMAIL
from .platform_utils import default_storage_root, is_android, storage_roots
from .tagwriter import SUPPORTED_EXTS
from .textutil import human_size
from . import updater


# ====================================================================== 触控文件浏览器
class MobileFileBrowser(QDialog):
    """手机触控友好的目录/文件选择器，直接访问手机存储路径。"""

    def __init__(self, parent=None, mode: str = "dir", start_dir: str | None = None, title: str = ""):
        super().__init__(parent)
        self.setObjectName("mobileFileDialog")
        self.mode = mode
        self.selected_path = ""
        self.selected_paths: list[str] = []
        self.current_dir = Path(start_dir) if start_dir and Path(start_dir).is_dir() else default_storage_root()
        self.setWindowTitle(title or (L("选择文件夹") if mode == "dir" else L("添加文件")))
        self.setMinimumSize(320, 420)
        self.resize(430, 820)
        self._build()
        self._go(self.current_dir, first=True)

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        head = QWidget()
        hl = QVBoxLayout(head)
        hl.setContentsMargins(16, 14, 12, 8)
        hl.setSpacing(4)
        top = QHBoxLayout()
        self.title_label = QLabel(self.windowTitle())
        self.title_label.setObjectName("mobilePageTitle")
        top.addWidget(self.title_label, 1)
        btn_cancel = QPushButton(L("取消"))
        btn_cancel.setObjectName("ghost")
        btn_cancel.setFixedHeight(42)
        btn_cancel.clicked.connect(self.reject)
        top.addWidget(btn_cancel)
        hl.addLayout(top)

        self.path_label = QLabel("")
        self.path_label.setObjectName("mobileHint")
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        hl.addWidget(self.path_label)
        root.addWidget(head)

        # 快捷入口（横向滑动）
        quick = QScrollArea()
        quick.setObjectName("mobileChips")
        quick.setFixedHeight(54)
        quick.setWidgetResizable(True)
        quick.setFrameShape(QFrame.NoFrame)
        quick.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        quick.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        inner = QWidget()
        inner.setObjectName("mobileChipsInner")
        ql = QHBoxLayout(inner)
        ql.setContentsMargins(12, 6, 12, 6)
        ql.setSpacing(8)
        quick_roots = list(storage_roots())
        for extra in (Path("/storage/emulated/0/Music"), Path("/storage/emulated/0/Download")):
            if extra.is_dir() and extra not in quick_roots:
                quick_roots.append(extra)
        for p in quick_roots[:5]:
            text = p.name or "内部存储"
            if str(p) in ("/storage/emulated/0", "/sdcard"):
                text = L("内部存储")
            elif p.name == "Music":
                text = "Music"
            elif p.name == "Download":
                text = "Download"
            b = QPushButton(text)
            b.setObjectName("chip")
            b.clicked.connect(lambda checked=False, path=str(p): self._go(Path(path)))
            ql.addWidget(b)
        ql.addStretch(1)
        quick.setWidget(inner)
        root.addWidget(quick)

        self.listw = QListWidget()
        self.listw.setSelectionMode(QAbstractItemView.SingleSelection if self.mode == "dir" else QAbstractItemView.ExtendedSelection)
        self.listw.setIconSize(QSize(30, 30))
        self.listw.setContentsMargins(8, 4, 8, 4)
        self.listw.setStyleSheet("QListWidget{margin:8px 10px;}")
        self.listw.itemClicked.connect(self._on_item_clicked)
        self.listw.itemSelectionChanged.connect(self._update_action_button)
        root.addWidget(self.listw, 1)

        self.hint_label = QLabel("")
        self.hint_label.setObjectName("mobileHint")
        self.hint_label.setWordWrap(True)
        self.hint_label.setContentsMargins(14, 2, 14, 2)
        root.addWidget(self.hint_label)
        self._update_hint()

        bar = QFrame()
        bar.setStyleSheet("QFrame{background:#ffffff;border-top:1px solid #e1e8f1;}")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 8, 12, 12)
        bl.setSpacing(8)
        self.btn_perm = QPushButton(L("存储权限"))
        self.btn_perm.setObjectName("ghost")
        self.btn_perm.setFixedHeight(46)
        self.btn_perm.clicked.connect(lambda: show_storage_permission_help(self))
        self.btn_up = QPushButton(L("上一级"))
        self.btn_up.setFixedHeight(46)
        self.btn_up.clicked.connect(self._go_parent)
        bl.addWidget(self.btn_up)
        bl.addWidget(self.btn_perm)
        bl.addStretch(1)
        self.btn_action = QPushButton(L("选择当前文件夹") if self.mode == "dir" else L("添加所选"))
        self.btn_action.setObjectName("primary")
        self.btn_action.setFixedHeight(46)
        self.btn_action.clicked.connect(self._accept_current)
        bl.addWidget(self.btn_action)
        root.addWidget(bar)

    def _update_hint(self) -> None:
        if self.mode == "dir":
            self.hint_label.setText(L("点击文件夹进入；进入目标文件夹后，点击右下角“选择当前文件夹”。"))
        else:
            self.hint_label.setText(L("点击音频文件可多选，选好后点击“添加所选”。"))

    def _go_parent(self) -> None:
        parent = self.current_dir.parent
        if parent != self.current_dir:
            self._go(parent)

    def _go(self, path: Path, first: bool = False) -> None:
        try:
            path = Path(path)
            if path.is_file():
                path = path.parent
            entries = list(os.scandir(path))
        except Exception as exc:  # noqa: BLE001
            self.listw.clear()
            item = QListWidgetItem(L("无法读取这个文件夹") + f"\n{type(exc).__name__}: {exc}\n\n" +
                                   L("请点击下方“存储权限”查看授权步骤，或返回上一级目录 / 切换快捷入口。"))
            item.setFlags(Qt.ItemIsEnabled)
            self.listw.addItem(item)
            self.current_dir = path if path.exists() else self.current_dir
            self.path_label.setText(str(self.current_dir))
            return
        try:
            self.current_dir = path.resolve()
        except Exception:  # noqa: BLE001
            self.current_dir = path
        self.path_label.setText(str(self.current_dir))
        self.listw.clear()

        dirs: list[tuple[str, Path]] = []
        files: list[tuple[str, Path, int]] = []
        for entry in entries:
            name = entry.name
            if name.startswith("."):
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    dirs.append((name, Path(entry.path)))
                elif entry.is_file(follow_symlinks=False) and Path(name).suffix.lower() in SUPPORTED_EXTS:
                    files.append((name, Path(entry.path), int(entry.stat().st_size)))
            except Exception:  # noqa: BLE001
                continue
        dirs.sort(key=lambda x: x[0].casefold())
        files.sort(key=lambda x: x[0].casefold())

        if self.current_dir.parent != self.current_dir:
            up = QListWidgetItem("⬆  " + L("上一级目录"))
            up.setData(Qt.UserRole, "__up__")
            self.listw.addItem(up)
        for name, p in dirs:
            it = QListWidgetItem("📁  " + name)
            it.setData(Qt.UserRole, str(p))
            it.setData(Qt.UserRole + 1, "dir")
            it.setToolTip(str(p))
            self.listw.addItem(it)
        for name, p, size in files:
            it = QListWidgetItem(f"🎵  {name}   ·   {human_size(size)}")
            it.setData(Qt.UserRole, str(p))
            it.setData(Qt.UserRole + 1, "file")
            it.setToolTip(str(p))
            self.listw.addItem(it)
        if not dirs and not files:
            empty = QListWidgetItem(L("（这个文件夹里没有子文件夹或支持的音频文件）"))
            empty.setFlags(Qt.ItemIsEnabled)
            self.listw.addItem(empty)
        self._update_action_button()
        if not first:
            self.listw.scrollToTop()

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.UserRole)
        if data == "__up__":
            self._go_parent()
            return
        if data and item.data(Qt.UserRole + 1) == "dir" and self.mode == "dir":
            self._go(Path(str(data)))

    def _selected_files(self) -> list[str]:
        out: list[str] = []
        for it in self.listw.selectedItems():
            if it.data(Qt.UserRole + 1) == "file" and it.data(Qt.UserRole):
                out.append(str(it.data(Qt.UserRole)))
        return out

    def _update_action_button(self) -> None:
        if self.mode == "dir":
            self.btn_action.setEnabled(True)
            self.btn_action.setText(L("选择当前文件夹"))
        else:
            n = len(self._selected_files())
            self.btn_action.setEnabled(n > 0)
            self.btn_action.setText(L("添加所选") + (f" ({n})" if n else ""))

    def _accept_current(self) -> None:
        if self.mode == "dir":
            self.selected_path = str(self.current_dir)
            self.accept()
        else:
            paths = self._selected_files()
            if paths:
                self.selected_paths = paths
                self.accept()

    @classmethod
    def pick_directory(cls, parent=None, start_dir: str = "", title: str = "") -> str:
        dlg = cls(parent, mode="dir", start_dir=start_dir or None, title=title)
        if dlg.exec() == QDialog.Accepted:
            return dlg.selected_path
        return ""

    @classmethod
    def pick_files(cls, parent=None, start_dir: str = "", title: str = "") -> list[str]:
        dlg = cls(parent, mode="files", start_dir=start_dir or None, title=title)
        if dlg.exec() == QDialog.Accepted:
            return dlg.selected_paths
        return []


def choose_directory_mobile(parent=None, start_dir: str = "", title: str = "") -> str:
    return MobileFileBrowser.pick_directory(parent, start_dir, title or L("选择文件夹"))


def choose_files_mobile(parent=None, start_dir: str = "", title: str = "") -> list[str]:
    return MobileFileBrowser.pick_files(parent, start_dir, title or L("添加文件"))


def show_storage_permission_help(parent=None) -> None:
    """说明 Android 存储权限的授权方式，并提供打开应用信息的尝试。"""
    box = QMessageBox(parent)
    box.setWindowTitle(L("存储权限说明"))
    box.setIcon(QMessageBox.Information)
    box.setText(L("如果看不到手机里的音乐文件夹，请允许 Zero Auto Tagger 访问存储："))
    box.setInformativeText(
        L("Android 11 及以上：\n"
          "1. 打开系统“设置” → “应用” → “Zero Auto Tagger”；\n"
          "2. 进入“权限” → “文件和媒体 / 音乐和音频”，允许访问；\n"
          "3. 若目录仍然为空，请在“特殊应用权限”中开启“所有文件访问权限”（用于写入歌曲标签、歌词与封面）。\n\n"
          "Android 10 及以下：在应用权限中允许“存储”读取与写入。\n\n"
          "授权后返回软件，重新进入文件夹即可。")
    )
    btn_settings = box.addButton(L("打开应用信息"), QMessageBox.ActionRole)
    box.addButton(L("知道了"), QMessageBox.AcceptRole)
    box.exec()
    if box.clickedButton() is btn_settings:
        opened = False
        for uri in ("package:org.zero.zeroautotagger", "android.settings.APPLICATION_DETAILS_SETTINGS"):
            try:
                if QDesktopServices.openUrl(QUrl(uri)):
                    opened = True
                    break
            except Exception:  # noqa: BLE001
                continue
        if not opened:
            QMessageBox.information(parent, L("存储权限说明"),
                                    L("请手动打开系统设置 → 应用 → Zero Auto Tagger → 权限进行授权。"))


# ====================================================================== 全部功能弹层
class MobileMoreDialog(QDialog):
    """手机端“全部功能”面板：把桌面菜单/工具栏的所有功能分类呈现。"""

    GROUPS = [
        ("文件与列表", ["change_dir", "manage_dirs", "add_dir", "add_files", "remove_rows", "clear_list"]),
        ("标签与编辑", ["save_tags", "clear_tags", "undo", "combo_tags", "select_all", "deselect", "refresh"]),
        ("批量与封面歌词", ["one_click", "batch_selected", "write_cover", "add_lyrics", "extract_cover"]),
        ("设置与帮助", ["settings", "toggle_left", "toggle_log", "help", "check_update", "contact_email", "about", "exit"]),
    ]

    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.win = win
        self.setObjectName("mobileSheetDialog")
        self.setWindowTitle(L("全部功能"))
        self.setMinimumSize(320, 420)
        screen = QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            self.resize(max(320, min(g.width(), 560)), max(420, min(g.height(), 900)))
        self._buttons: list[tuple[object, QPushButton]] = []
        self._build()
        self._refresh_states()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        head = QFrame()
        head.setStyleSheet("QFrame{background:#ffffff;border-bottom:1px solid #e0e8f1;}")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(16, 12, 12, 12)
        title = QLabel(L("全部功能"))
        title.setObjectName("mobilePageTitle")
        hl.addWidget(title, 1)
        close_btn = QPushButton(L("关闭"))
        close_btn.setObjectName("ghost")
        close_btn.setFixedHeight(42)
        close_btn.clicked.connect(self.accept)
        hl.addWidget(close_btn)
        root.addWidget(head)

        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setStyleSheet("QScrollArea{background:#f3f6fb;}")
        body = QWidget()
        body.setStyleSheet("background:#f3f6fb;")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(12, 4, 12, 18)
        lay.setSpacing(4)
        sc.setWidget(body)
        root.addWidget(sc, 1)

        for group_title, keys in self.GROUPS:
            lay.addWidget(self._section(group_title))
            grid = QGridLayout()
            grid.setHorizontalSpacing(8)
            grid.setVerticalSpacing(8)
            row = 0
            col = 0
            for key in keys:
                act = self.win.actions.get(key)
                if act is None:
                    continue
                btn = self._action_button(act.text(), act.icon(), act.isCheckable())
                btn.clicked.connect(lambda checked=False, a=act: self._trigger_action(a))
                grid.addWidget(btn, row, col)
                self._buttons.append((act, btn))
                col += 1
                if col >= 2:
                    col = 0
                    row += 1
            lay.addLayout(grid)

        # 语言
        lay.addWidget(self._section("界面语言"))
        lang_grid = QGridLayout()
        lang_grid.setHorizontalSpacing(8)
        lang_grid.setVerticalSpacing(8)
        for i, (code, name) in enumerate((("zh_CN", "简体中文"), ("zh_TW", "繁體中文"), ("en_US", "English"))):
            act = self.win.lang_actions.get(code)
            if act is None:
                continue
            btn = self._action_button(name, None, True)
            btn.clicked.connect(lambda checked=False, a=act: self._trigger_action(a))
            lang_grid.addWidget(btn, 0, i)
            self._buttons.append((act, btn))
        lay.addLayout(lang_grid)

        # 标签源
        lay.addWidget(self._section("标签源开关"))
        src_grid = QGridLayout()
        src_grid.setHorizontalSpacing(8)
        src_grid.setVerticalSpacing(8)
        r = c = 0
        for sid, act in self.win.source_actions.items():
            btn = self._action_button(act.text(), None, True)
            btn.clicked.connect(lambda checked=False, a=act: self._trigger_action(a))
            src_grid.addWidget(btn, r, c)
            self._buttons.append((act, btn))
            c += 1
            if c >= 2:
                c = 0
                r += 1
        lay.addLayout(src_grid)
        lay.addStretch(1)

    @staticmethod
    def _section(text: str) -> QLabel:
        lb = QLabel(L(text))
        lb.setObjectName("mobileSectionTitle")
        return lb

    @staticmethod
    def _action_button(text: str, icon, checkable: bool) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("sheetAction")
        btn.setCheckable(bool(checkable))
        btn.setMinimumHeight(46)
        btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        if icon is not None and not icon.isNull():
            btn.setIcon(icon)
            btn.setIconSize(QSize(20, 20))
        return btn

    def _refresh_states(self) -> None:
        for act, btn in self._buttons:
            try:
                btn.setEnabled(act.isEnabled())
                btn.setChecked(act.isChecked())
                btn.setText(act.text())
                if act.icon() is not None and not act.icon().isNull():
                    btn.setIcon(act.icon())
            except Exception:  # noqa: BLE001
                pass

    def _trigger_action(self, act) -> None:
        if act in self.win.actions.values() and act.isCheckable():
            # 语言、标签源、日志等开关：留在面板内更新状态
            act.trigger()
            self._refresh_states()
            return
        self.accept()
        QTimer.singleShot(0, act.trigger)

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        QTimer.singleShot(0, lambda: fade_in(self))


def fade_in(widget: QWidget, duration: int = 190) -> None:
    """给页面/弹层加一个轻量的淡入动画。"""
    if widget is None or not widget.isVisible():
        return
    try:
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
        anim = QPropertyAnimation(eff, b"opacity", widget)
        anim.setDuration(duration)
        anim.setStartValue(0.2)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda w=widget: w.setGraphicsEffect(None))
        anim.start(QPropertyAnimation.DeleteWhenStopped)
    except Exception:  # noqa: BLE001
        pass


# ====================================================================== 移动端主窗口
class MobileMainWindow(MainWindow):
    """竖屏单栏 / 横屏双栏自适应的移动端主窗口，复用 MainWindow 的全部功能。"""

    CHIP_KEYS = [
        ("change_dir", "选择目录"), ("add_files", "添加文件"), ("save_tags", "保存标签"),
        ("one_click", "一键补全"), ("write_cover", "写入封面"), ("add_lyrics", "下载歌词"),
        ("combo_tags", "组合编辑"), ("undo", "撤销"), ("refresh", "刷新"),
    ]

    def __init__(self, settings=None):
        self._mobile_ready = False
        self._mobile_landscape: bool | None = None
        self._mobile_page = "list"
        self._mobile_log_visible = False
        super().__init__(settings)
        self._setup_mobile()
        self._mobile_ready = True
        self._retranslate()
        self._apply_orientation(force=True)

    # ------------------------------------------------------------------ 构建移动布局
    def _setup_mobile(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.MOBILE_STYLESHEET)
        self.setStyleSheet("")
        self.setMinimumSize(0, 0)
        self.setObjectName("mainWindow")
        screen = QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            if g.width() > 0 and g.height() > 0:
                self.resize(g.width(), g.height())

        # 隐藏桌面菜单栏与工具栏（所有动作在移动界面中均可触达）
        self.menuBar().setVisible(False)
        self.toolbar.setVisible(False)

        # 日志：移除桌面 QDockWidget，改用移动端内容页里的独立日志视图
        self.log_dock.setWidget(None)
        self.removeDockWidget(self.log_dock)
        self.log_dock.hide()
        self.log_dock.deleteLater()
        self.mobile_log_view = QPlainTextEdit()
        self.mobile_log_view.setReadOnly(True)
        self.mobile_log_view.setMaximumBlockCount(4000)
        self.log_view = self.mobile_log_view

        # 取出中央区域
        splitter = self.takeCentralWidget()
        splitter.setParent(None)
        splitter.setChildrenCollapsible(True)
        splitter.setHandleWidth(1)
        self.splitter = splitter
        self.mobile_right = splitter.widget(1)
        orig_left = self.left_panel
        orig_left.setParent(None)

        # 左面板手机化：整体放入纵向滚动区，横屏较矮时仍可顺畅滚动查看全部字段与歌词
        self.mobile_left_scroll = QScrollArea()
        self.mobile_left_scroll.setWidgetResizable(True)
        self.mobile_left_scroll.setFrameShape(QFrame.NoFrame)
        self.mobile_left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.mobile_left_scroll.setStyleSheet(
            "QScrollArea{background:#f3f6fb;border:none;}"
            "QScrollArea > QWidget > QWidget{background:#f3f6fb;}"
        )
        orig_left.setStyleSheet("QFrame#leftPanel{background:#f3f6fb;border:none;}")
        self.mobile_left_scroll.setWidget(orig_left)
        self.mobile_left = QFrame()
        self.mobile_left.setObjectName("leftPanel")
        mlv = QVBoxLayout(self.mobile_left)
        mlv.setContentsMargins(0, 0, 0, 0)
        mlv.setSpacing(0)
        mlv.addWidget(self.mobile_left_scroll)
        splitter.insertWidget(0, self.mobile_left)
        self.mobile_left.setMinimumWidth(0)
        self.mobile_left.setMaximumWidth(16777215)
        self.mobile_left.setVisible(True)
        self.mobile_right.setVisible(True)

        # 左面板手机化：缩小封面、加大触控间距
        ll = orig_left.layout()
        if ll is not None:
            ll.setContentsMargins(12, 10, 12, 10)
            ll.setSpacing(8)
        self.cover_label.setFixedSize(112, 112)
        self.lyric_preview.setMaximumHeight(88)
        self.lyric_preview.setMinimumHeight(54)
        self.left_cover_btn.setObjectName("primary")
        self.left_cover_btn.setMinimumHeight(40)
        self.left_cover_btn.style().unpolish(self.left_cover_btn)
        self.left_cover_btn.style().polish(self.left_cover_btn)
        scroll = orig_left.findChild(QScrollArea)
        if scroll is not None and scroll.widget() is not None:
            scroll.setMinimumHeight(90)
            form = scroll.widget().layout()
            if isinstance(form, QFormLayout):
                form.setContentsMargins(0, 2, 2, 2)
                form.setHorizontalSpacing(8)
                form.setVerticalSpacing(8)
                form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        for ed in getattr(self, "field_edits", {}).values():
            ed.setMinimumHeight(40)

        # 右侧：空状态卡片 + 歌曲表格
        rl = self.mobile_right.layout()
        self.mobile_empty = QWidget()
        self.mobile_empty.setStyleSheet("background:#f3f6fb;")
        ev = QVBoxLayout(self.mobile_empty)
        ev.setContentsMargins(24, 24, 24, 24)
        ev.setSpacing(12)
        ev.addStretch(2)
        ico = QLabel()
        ico.setAlignment(Qt.AlignCenter)
        ico.setPixmap(icons.app_pixmap(104))
        ev.addWidget(ico, 0, Qt.AlignHCenter)
        self.mobile_empty_title = QLabel(L("还没有加载音乐"))
        self.mobile_empty_title.setAlignment(Qt.AlignCenter)
        self.mobile_empty_title.setStyleSheet("font-size:19px;font-weight:800;color:#1a426a;")
        ev.addWidget(self.mobile_empty_title)
        self.mobile_empty_hint = QLabel(L("点击下方按钮选择手机里的音乐文件夹，\n或逐首添加音频文件。"))
        self.mobile_empty_hint.setAlignment(Qt.AlignCenter)
        self.mobile_empty_hint.setWordWrap(True)
        self.mobile_empty_hint.setObjectName("mobileHint")
        ev.addWidget(self.mobile_empty_hint)
        self.mobile_empty_btn = QPushButton(L("选择音乐文件夹"))
        self.mobile_empty_btn.setObjectName("primary")
        self.mobile_empty_btn.setMinimumHeight(48)
        self.mobile_empty_btn.setMinimumWidth(210)
        self.mobile_empty_btn.clicked.connect(lambda: self.actions["change_dir"].trigger())
        ev.addWidget(self.mobile_empty_btn, 0, Qt.AlignHCenter)
        ev.addStretch(3)
        if rl is not None:
            rl.insertWidget(0, self.mobile_empty)

        # 顶部渐变标题栏
        root = QWidget()
        root.setObjectName("mobileRoot")
        rv = QVBoxLayout(root)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)

        self.mobile_topbar = QFrame()
        self.mobile_topbar.setObjectName("mobileTopBar")
        self.mobile_topbar.setFixedHeight(58)
        tl = QHBoxLayout(self.mobile_topbar)
        tl.setContentsMargins(12, 5, 10, 5)
        tl.setSpacing(10)
        app_ico = QLabel()
        app_ico.setFixedSize(38, 38)
        app_ico.setAlignment(Qt.AlignCenter)
        pm = icons.app_pixmap(38)
        if not pm.isNull():
            app_ico.setPixmap(pm)
        tl.addWidget(app_ico)
        tb = QVBoxLayout()
        tb.setSpacing(0)
        self.mobile_title = QLabel("Zero Auto Tagger")
        self.mobile_title.setObjectName("mobileAppTitle")
        tb.addWidget(self.mobile_title)
        self.mobile_subtitle = QLabel(f"v{APP_VERSION} · " + L("音乐元数据工坊"))
        self.mobile_subtitle.setObjectName("mobileAppSub")
        tb.addWidget(self.mobile_subtitle)
        tl.addLayout(tb, 1)
        self.mobile_all_btn = QPushButton(L("全部功能"))
        self.mobile_all_btn.setObjectName("mobileTopButton")
        self.mobile_all_btn.clicked.connect(self._show_more_dialog)
        tl.addWidget(self.mobile_all_btn)
        rv.addWidget(self.mobile_topbar)

        # 快捷动作胶囊（可横向滑动）
        self.mobile_chips_scroll = QScrollArea()
        self.mobile_chips_scroll.setObjectName("mobileChips")
        self.mobile_chips_scroll.setFixedHeight(58)
        self.mobile_chips_scroll.setWidgetResizable(True)
        self.mobile_chips_scroll.setFrameShape(QFrame.NoFrame)
        self.mobile_chips_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.mobile_chips_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        chips_inner = QWidget()
        chips_inner.setObjectName("mobileChipsInner")
        chl = QHBoxLayout(chips_inner)
        chl.setContentsMargins(10, 7, 10, 7)
        chl.setSpacing(8)
        self.mobile_chip_buttons: dict[str, QPushButton] = {}
        for key, _short in self.CHIP_KEYS:
            act = self.actions.get(key)
            if act is None:
                continue
            btn = QPushButton(act.text())
            btn.setObjectName("chip")
            btn.setIcon(act.icon())
            btn.setIconSize(QSize(20, 20))
            btn.setMinimumHeight(40)
            btn.clicked.connect(lambda checked=False, a=act: a.trigger())
            chl.addWidget(btn)
            self.mobile_chip_buttons[key] = btn
        chl.addStretch(1)
        self.mobile_chips_scroll.setWidget(chips_inner)
        try:
            QScroller.grabGesture(self.mobile_chips_scroll.viewport(), QScroller.TouchGesture)
        except Exception:  # noqa: BLE001
            pass
        rv.addWidget(self.mobile_chips_scroll)

        # 内容堆叠：歌曲区域 + 日志页
        self.mobile_stack = QStackedWidget()
        content_page = QWidget()
        cpl = QVBoxLayout(content_page)
        cpl.setContentsMargins(0, 0, 0, 0)
        cpl.setSpacing(0)
        cpl.addWidget(splitter)
        self.mobile_stack.addWidget(content_page)

        log_page = QWidget()
        log_page.setStyleSheet("background:#f3f6fb;")
        logl = QVBoxLayout(log_page)
        logl.setContentsMargins(12, 10, 12, 10)
        logl.setSpacing(8)
        log_head = QHBoxLayout()
        log_title = QLabel(L("处理日志"))
        log_title.setObjectName("mobilePageTitle")
        log_head.addWidget(log_title, 1)
        clear_log_btn = QPushButton(L("清空日志"))
        clear_log_btn.setFixedHeight(40)
        clear_log_btn.clicked.connect(self.mobile_log_view.clear)
        log_head.addWidget(clear_log_btn)
        logl.addLayout(log_head)
        self.mobile_log_view.setObjectName("mobileLogView")
        self.mobile_log_view.setStyleSheet(
            "QPlainTextEdit{background:#ffffff;border:1px solid #dce5ef;border-radius:14px;padding:10px;font-size:13px;}"
        )
        logl.addWidget(self.mobile_log_view, 1)
        self.mobile_stack.addWidget(log_page)
        self.mobile_log_page = log_page
        rv.addWidget(self.mobile_stack, 1)

        # 底部导航
        self.mobile_nav = QFrame()
        self.mobile_nav.setObjectName("mobileBottomNav")
        self.mobile_nav.setFixedHeight(66)
        nl = QHBoxLayout(self.mobile_nav)
        nl.setContentsMargins(10, 5, 10, 6)
        nl.setSpacing(6)
        self.mobile_nav_buttons: dict[str, QPushButton] = {}
        nav_specs = [("list", "歌曲列表", "select_all"), ("detail", "歌曲信息", "batch_edit"),
                     ("log", "处理日志", "refresh"), ("more", "全部功能", "auto_all")]
        for key, text, icon_name in nav_specs:
            b = QPushButton(L(text))
            b.setObjectName("navBtn")
            b.setIcon(icons.make_icon(icon_name, 22))
            b.setIconSize(QSize(22, 22))
            b.setMinimumHeight(50)
            b.setCheckable(key in ("list", "detail", "log"))
            b.clicked.connect(lambda checked=False, k=key: self._on_nav_clicked(k))
            nl.addWidget(b, 1)
            self.mobile_nav_buttons[key] = b
        rv.addWidget(self.mobile_nav)

        self.setCentralWidget(root)

        # 状态栏紧凑化
        self.progress.setFixedWidth(94)
        self.progress.setFixedHeight(10)
        self.progress_text.setStyleSheet("font-size:11px;color:#5d6d7c;")
        self.stop_btn.setFixedHeight(30)
        self.stop_btn.setFixedWidth(58)
        self.status_label.setStyleSheet("font-size:12px;color:#40556b;")

        # 保存桌面布局引用，便于横竖屏切换
        self._mobile_content_page = content_page
        self._mobile_log_title = log_title

    # ------------------------------------------------------------------ 方向与页面切换
    def _is_landscape(self) -> bool:
        return self.width() >= 560 and self.width() >= int(self.height() * 1.08)

    def _apply_orientation(self, force: bool = False) -> None:
        if not getattr(self, "_mobile_ready", False):
            return
        landscape = self._is_landscape()
        if not force and landscape == self._mobile_landscape:
            # 尺寸变化时仍更新左栏宽度
            if landscape:
                self.mobile_left.setMaximumWidth(max(340, int(self.width() * 0.45)))
            return
        self._mobile_landscape = landscape
        self.splitter.setHandleWidth(1 if landscape else 0)
        if landscape:
            self.mobile_topbar.setFixedHeight(50)
            self.mobile_chips_scroll.setFixedHeight(50)
            self.mobile_nav.setFixedHeight(52)
            self.cover_label.setFixedSize(96, 96)
            self.lyric_preview.setMaximumHeight(60)
            self.mobile_left.setMinimumWidth(0)
            self.mobile_left.setMaximumWidth(max(340, int(self.width() * 0.45)))
            show_left = self._left_panel_enabled()
            self.mobile_left.setVisible(show_left)
            self.mobile_right.setVisible(True)
            if show_left:
                self.splitter.setSizes([int(self.width() * 0.42), int(self.width() * 0.58)])
            else:
                self.splitter.setSizes([0, max(1, self.width())])
            self.mobile_nav_buttons["list"].setVisible(True)
            self.mobile_nav_buttons["detail"].setVisible(False)
            self.mobile_nav_buttons["log"].setVisible(True)
            self.mobile_nav_buttons["more"].setVisible(True)
        else:
            self.mobile_topbar.setFixedHeight(58)
            self.mobile_chips_scroll.setFixedHeight(58)
            self.mobile_nav.setFixedHeight(66)
            self.cover_label.setFixedSize(112, 112)
            self.lyric_preview.setMaximumHeight(88)
            self.mobile_left.setMaximumWidth(16777215)
            self.mobile_left.setMinimumWidth(0)
            show_log = self._mobile_page == "log"
            left_on = self._left_panel_enabled()
            show_left = (not show_log) and self._mobile_page == "detail" and left_on
            show_right = (not show_log) and (self._mobile_page == "list" or not left_on)
            self.mobile_left.setVisible(show_left)
            self.mobile_right.setVisible(show_right)
            for k in ("list", "detail"):
                self.mobile_nav_buttons[k].setVisible(True)
        self._configure_table_columns(landscape)
        self._sync_nav_state()
        self._sync_empty_state()
        if self.rows:
            sel = self._selected_rows()
            self._populate_fields(sel[0] if sel else None, len(sel))

    def _configure_table_columns(self, landscape: bool) -> None:
        if not hasattr(self, "table") or self.table.columnCount() < 13:
            return
        visible = {0, 1, 2, 3, 12} if landscape else {0, 1, 12}
        for c in range(self.table.columnCount()):
            self.table.setColumnHidden(c, c not in visible)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        for c in range(self.table.columnCount()):
            if c in visible:
                header.setSectionResizeMode(c, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 82 if not landscape else 84)
        self.table.setColumnWidth(1, 180)  # 随后由 Stretch 接管
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        if landscape:
            self.table.setColumnWidth(2, 140)
            self.table.setColumnWidth(3, 112)
            self.table.setColumnWidth(12, 64)
        else:
            self.table.setColumnWidth(12, 58)
        self.table.verticalHeader().setDefaultSectionSize(50 if landscape else 58)
        try:
            self.table.horizontalHeader().setFixedHeight(40 if not landscape else 34)
        except Exception:  # noqa: BLE001
            pass

    def _sync_nav_state(self) -> None:
        if not hasattr(self, "mobile_nav_buttons"):
            return
        page = self._mobile_page
        log_on = page == "log"
        self.mobile_nav_buttons["list"].blockSignals(True)
        self.mobile_nav_buttons["detail"].blockSignals(True)
        self.mobile_nav_buttons["log"].blockSignals(True)
        if self._mobile_landscape:
            self.mobile_nav_buttons["list"].setChecked(page != "log")
            self.mobile_nav_buttons["detail"].setChecked(False)
        else:
            self.mobile_nav_buttons["list"].setChecked(page == "list")
            self.mobile_nav_buttons["detail"].setChecked(page == "detail")
        self.mobile_nav_buttons["log"].setChecked(log_on)
        self.mobile_nav_buttons["list"].blockSignals(False)
        self.mobile_nav_buttons["detail"].blockSignals(False)
        self.mobile_nav_buttons["log"].blockSignals(False)
        act = self.actions.get("toggle_log") if hasattr(self, "actions") else None
        if act is not None:
            act.blockSignals(True)
            act.setChecked(log_on)
            act.blockSignals(False)

    def _on_nav_clicked(self, key: str) -> None:
        if key == "more":
            self._show_more_dialog()
            self._sync_nav_state()
            return
        self._show_mobile_page(key)

    def _show_mobile_page(self, page: str, animate: bool = True) -> None:
        if not getattr(self, "_mobile_ready", False):
            return
        if page == "detail" and not self._left_panel_enabled():
            page = "list"
        old_page = self._mobile_page
        self._mobile_page = page
        if page == "log":
            self.mobile_stack.setCurrentIndex(1)
            if animate:
                fade_in(self.mobile_log_page)
        else:
            self.mobile_stack.setCurrentIndex(0)
            if self._mobile_landscape:
                show_left = self._left_panel_enabled()
                self.mobile_left.setVisible(show_left)
                self.mobile_right.setVisible(True)
                if show_left:
                    self.splitter.setSizes([int(self.width() * 0.42), int(self.width() * 0.58)])
                else:
                    self.splitter.setSizes([0, max(1, self.width())])
            else:
                show_left = page == "detail" and self._left_panel_enabled()
                self.mobile_left.setVisible(show_left)
                self.mobile_right.setVisible(not show_left)
                if animate and old_page != page:
                    fade_in(self.mobile_left if show_left else self.mobile_right)
        self._sync_nav_state()
        self._sync_empty_state()
        self._update_actions()

    def _show_more_dialog(self) -> None:
        dlg = MobileMoreDialog(self, self)
        dlg.exec()

    # ------------------------------------------------------------------ 覆盖桌面刷新/翻译/动作
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if getattr(self, "_mobile_ready", False):
            self._apply_orientation()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if getattr(self, "_mobile_ready", False):
            self._apply_orientation()

    def _retranslate(self) -> None:
        super()._retranslate()
        if not getattr(self, "_mobile_ready", False):
            return
        self.mobile_title.setText("Zero Auto Tagger")
        self.mobile_subtitle.setText(f"v{APP_VERSION} · " + L("音乐元数据工坊"))
        self.mobile_all_btn.setText(L("全部功能"))
        short_map = {
            "change_dir": "选择目录", "add_files": "添加文件", "save_tags": "保存标签",
            "one_click": "一键补全", "write_cover": "写入封面", "add_lyrics": "下载歌词",
            "combo_tags": "组合编辑", "undo": "撤销", "refresh": "刷新",
        }
        for key, btn in self.mobile_chip_buttons.items():
            act = self.actions.get(key)
            if act is not None:
                btn.setText(L(short_map.get(key, act.text())))
        nav_text = {"list": "歌曲列表", "detail": "歌曲信息", "log": "处理日志", "more": "全部功能"}
        for key, btn in self.mobile_nav_buttons.items():
            btn.setText(L(nav_text[key]))
        self.mobile_empty_title.setText(L("还没有加载音乐"))
        self.mobile_empty_hint.setText(L("点击下方按钮选择手机里的音乐文件夹，\n或逐首添加音频文件。"))
        self.mobile_empty_btn.setText(L("选择音乐文件夹"))
        if hasattr(self, "_mobile_log_title"):
            self._mobile_log_title.setText(L("处理日志"))
        self._sync_nav_state()

    def _update_actions(self) -> None:
        super()._update_actions()
        if not getattr(self, "_mobile_ready", False):
            return
        for key, btn in self.mobile_chip_buttons.items():
            act = self.actions.get(key)
            if act is not None:
                btn.setEnabled(act.isEnabled())
        self._sync_empty_state()

    def _sync_empty_state(self) -> None:
        if not hasattr(self, "mobile_empty"):
            return
        has_rows = bool(self.rows)
        self.table.setVisible(has_rows)
        self.mobile_empty.setVisible(not has_rows)

    # ------------------------------------------------------------------ 日志
    def _left_panel_enabled(self) -> bool:
        act = getattr(self, "actions", {}).get("toggle_left")
        return True if act is None else bool(act.isChecked())

    def _toggle_left(self, checked: bool) -> None:
        """移动端“显示 / 隐藏标签面板”：横屏隐藏左栏让列表占满，竖屏隐藏详情返回列表。"""
        if not getattr(self, "_mobile_ready", False):
            return
        checked = bool(checked)
        self.left_panel.setVisible(checked)
        if self._mobile_page == "log":
            return
        if self._is_landscape():
            self.mobile_left.setVisible(checked)
            self.mobile_right.setVisible(True)
            if checked:
                self.splitter.setSizes([int(self.width() * 0.42), int(self.width() * 0.58)])
            else:
                self.splitter.setSizes([0, max(1, self.width())])
        elif checked:
            self._show_mobile_page("detail")
        elif self._mobile_page == "detail":
            self._show_mobile_page("list")
        self._sync_nav_state()

    def _toggle_log(self, checked: bool) -> None:
        if not getattr(self, "_mobile_ready", False):
            return
        self._mobile_log_visible = bool(checked)
        if checked:
            self._show_mobile_page("log")
        elif self._mobile_page == "log":
            self._show_mobile_page("detail" if self._mobile_landscape else "list")

    def _log_dock_visibility(self, visible: bool) -> None:
        if not getattr(self, "_mobile_ready", False):
            return
        self._toggle_log(visible)

    # ------------------------------------------------------------------ 触控文件选择
    def _browser_start(self) -> str:
        s = self.settings
        for c in [s.last_work_dir] + list(s.active_dirs) + list(s.work_dirs):
            try:
                if c and Path(c).is_dir():
                    return c
            except Exception:  # noqa: BLE001
                continue
        return str(default_storage_root())

    def _change_work_dir(self) -> None:
        d = MobileFileBrowser.pick_directory(self, self._browser_start(), L("改变工作目录"))
        if d:
            self._set_work_dir(d, save=True)

    def _add_dir(self) -> None:
        d = MobileFileBrowser.pick_directory(self, self._browser_start(), L("添加目录"))
        if d:
            self._set_work_dir(d, save=True)

    def _add_files(self) -> None:
        paths = MobileFileBrowser.pick_files(self, self._browser_start(), L("添加文件"))
        if paths:
            self._load_paths(paths, clear=False)

    # ------------------------------------------------------------------ 帮助 / 关于 / 更新
    def _show_help(self) -> None:
        text = ""
        from .ui_main import _resource_dirs
        for base in _resource_dirs():
            for name in ("README.md", "assets/README.md"):
                p = base / name
                try:
                    if p.exists():
                        text = p.read_text(encoding="utf-8")
                        break
                except Exception:  # noqa: BLE001
                    continue
            if text:
                break
        dlg = QDialog(self)
        dlg.setObjectName("mobileSheetDialog")
        dlg.setWindowTitle(L("使用说明"))
        dlg.setMinimumSize(320, 420)
        screen = QApplication.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            dlg.resize(max(320, int(g.width() * 0.94)), max(420, int(g.height() * 0.88)))
        vl = QVBoxLayout(dlg)
        vl.setContentsMargins(12, 12, 12, 12)
        vl.setSpacing(8)
        head = QHBoxLayout()
        title = QLabel(L("使用说明"))
        title.setObjectName("mobilePageTitle")
        head.addWidget(title, 1)
        close_btn = QPushButton(L("关闭"))
        close_btn.clicked.connect(dlg.accept)
        head.addWidget(close_btn)
        vl.addLayout(head)
        browser = QPlainTextEdit()
        browser.setReadOnly(True)
        browser.setPlainText(text or (
            "Zero Auto Tagger Android 版\n\n"
            "1. 点击“选择目录”选择手机里的音乐文件夹；\n"
            "2. 在“歌曲列表”中点选歌曲；\n"
            "3. 在“歌曲信息”中修改标签、查看封面与歌词；\n"
            "4. 点击“保存标签”写入；或点击“一键补全”自动匹配元数据、封面、歌词；\n"
            "5. “全部功能”中可打开设置、组合编辑、写入封面、下载歌词、检查更新等全部功能。\n\n"
            "横屏时自动切换为左右双栏布局，竖屏时使用单栏页面切换。"
        ))
        vl.addWidget(browser, 1)
        dlg.exec()

    # ------------------------------------------------------------------ Android 更新引导
    def _start_update_download(self, info) -> None:
        if info.mode == "android" or is_android():
            url = info.page_url or updater.offer_manual_download_url(info)
            self._log(f"[*] 前往发布页下载 Android 新版本 v{info.version}：{url}")
            QDesktopServices.openUrl(QUrl(url))
            QMessageBox.information(
                self, L("发现新版本"),
                f"发现新版本 v{info.version}。\n\n{info.changelog or ''}\n\n"
                + L("Android 版请前往发布页下载最新的 APK 安装包：") + f"\n{url}",
            )
            return
        super()._start_update_download(info)


# 兼容旧版导入路径（供 ui_settings 延迟引用）
__all__ = [
    "MobileMainWindow", "MobileFileBrowser", "MobileMoreDialog",
    "choose_directory_mobile", "choose_files_mobile", "show_storage_permission_help",
    "fade_in",
]
