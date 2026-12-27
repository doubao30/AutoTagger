# -*- coding: utf-8 -*-
"""设置对话框（v1.8.0）：标签源 → 歌词下载 → 封面选项 → 一键补全 → 重命名与整理 → 工作目录 → 性能与其他。"""
from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit,
    QPushButton, QScrollArea, QSlider, QSpinBox, QStackedWidget, QTableWidget,
    QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from . import cover as covermod
from . import icons, lyrics as lyricmod
from .i18n import L, set_language
from .platform_utils import is_mobile
from .models import (
    APP_VERSION, AUTHOR_EMAIL, DEFAULT_SOURCE_ORDER, ID3_PLANS, LAYOUT_OPTIONS,
    LYRIC_ENCODINGS, LYRIC_SOURCE_NAMES, Settings, SOURCE_NAMES,
)

CAPABILITIES = {
    "qq": "标题、艺术家、专辑、年份、封面、歌词、作词、作曲",
    "kugou": "标题、艺术家、专辑、年份、封面、歌词、作词、作曲",
    "netease": "标题、艺术家、专辑、年份、封面、歌词、作词、作曲",
    "itunes": "标题、艺术家、专辑、年份、封面、作词、作曲",
    "musicbrainz": "标题、艺术家、专辑、年份、作词、作曲",
    "kuwo": "标题、艺术家、专辑、封面、歌词",
    "deezer": "标题、艺术家、专辑、年份、封面",
    "lrclib": "原版歌词、同步歌词（仅歌词源）",
}


class PageHeader(QWidget):
    """设置页顶部：大图标配图 + 标题 + 说明，参考 MusicTag 的图文设置页。"""

    def __init__(self, icon_name: str, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 8)
        lay.setSpacing(12)
        ico = QLabel()
        ico.setPixmap(icons.make_icon(icon_name, 30).pixmap(54, 54))
        ico.setFixedSize(56, 56)
        ico.setAlignment(Qt.AlignCenter)
        ico.setStyleSheet("background:#ffffff;border:1px solid #c9c9c9;")
        lay.addWidget(ico)
        box = QVBoxLayout()
        box.setSpacing(3)
        t = QLabel(L(title))
        t.setStyleSheet("font-size:15px;font-weight:bold;color:#1f3a5f;")
        box.addWidget(t)
        if subtitle:
            sub = QLabel(L(subtitle))
            sub.setWordWrap(True)
            sub.setStyleSheet("color:#666666;")
            box.addWidget(sub)
        lay.addLayout(box, 1)


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None, initial_page: int = 0):
        super().__init__(parent)
        self.settings = copy.deepcopy(settings)
        set_language(self.settings.language)
        self.setObjectName("settingsDialog")
        self.setWindowTitle(f"{L('设置')} · Zero Auto Tagger v{APP_VERSION}")
        self.mobile = is_mobile()
        if self.mobile:
            self.resize(430, 860)
            self.setMinimumSize(320, 360)
        else:
            self.resize(1120, 800)
            self.setMinimumSize(980, 700)
        self._building = True
        self._initial_page = initial_page
        self.w: dict[str, QWidget] = {}
        self._source_rows: list[tuple[str, str]] = []  # (sid, display)
        self._lyric_rows: list[tuple[str, str]] = []
        self._build()
        self._building = False
        self._update_lyric_preview()

    # ------------------------------------------------------------------ 布局
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        if self.mobile:
            # 手机端：顶部横向滑动分页标签 + 全宽内容区
            body = QVBoxLayout()
            body.setContentsMargins(10, 10, 10, 6)
            body.setSpacing(8)
            self.nav = QListWidget()
            self.nav.setFlow(QListWidget.LeftToRight)
            self.nav.setWrapping(False)
            self.nav.setViewMode(QListWidget.ListMode)
            self.nav.setFixedHeight(64)
            self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.nav.setStyleSheet(
                "QListWidget{border:1px solid #d9e3ef;background:#ffffff;border-radius:14px;padding:4px;}"
                "QListWidget::item{padding:8px 10px;border-radius:10px;border-bottom:none;margin-right:4px;}"
                "QListWidget::item:selected{background:#dcebfa;color:#0e3c6b;font-weight:700;}"
            )
            self.nav.setIconSize(QSize(22, 22))
            body.addWidget(self.nav)
            self.stack = QStackedWidget()
            body.addWidget(self.stack, 1)
            root.addLayout(body, 1)
        else:
            body = QHBoxLayout()
            body.setContentsMargins(12, 12, 12, 8)
            body.setSpacing(12)
            self.nav = QListWidget()
            self.nav.setFixedWidth(165)
            self.nav.setStyleSheet(
                "QListWidget{border:1px solid #adadad;background:#f7f9fc;}"
                "QListWidget::item{padding:9px 10px;}"
                "QListWidget::item:selected{background:#cce8ff;color:#0b3b66;font-weight:bold;}"
            )
            self.nav.setIconSize(QSize(22, 22))
            body.addWidget(self.nav)

            self.stack = QStackedWidget()
            body.addWidget(self.stack, 1)
            root.addLayout(body, 1)

        pages = [
            ("标签源", "cover", self._page_sources),
            ("歌词下载", "lyrics", self._page_lyrics),
            ("封面选项", "cover", self._page_cover),
            ("一键补全", "auto_all", self._page_auto),
            ("重命名与整理", "batch_edit", self._page_rename),
            ("工作目录", "manage_workdir", self._page_dirs),
            ("性能与其他", "refresh", self._page_misc),
        ]
        for title, icon_name, builder in pages:
            item = QListWidgetItem(icons.make_icon(icon_name, 20), L(title))
            if self.mobile:
                item.setSizeHint(QSize(126, 50))
            self.nav.addItem(item)
            self.stack.addWidget(self._wrap_scroll(builder()))

        # 底部按钮栏
        bar = QFrame()
        if self.mobile:
            bar.setStyleSheet("QFrame{border-top:1px solid #e0e7f0;background:#ffffff;}")
        else:
            bar.setStyleSheet("QFrame{border-top:1px solid #d0d0d0;background:#f0f0f0;}")
        bl = QHBoxLayout(bar)
        if self.mobile:
            bl.setContentsMargins(10, 8, 10, 12)
            bl.setSpacing(8)
        else:
            bl.setContentsMargins(14, 8, 14, 8)
        reset_btn = QPushButton(L("恢复默认"))
        if self.mobile:
            reset_btn.setMinimumHeight(46)
        reset_btn.clicked.connect(self._reset_defaults)
        bl.addWidget(reset_btn)
        bl.addStretch(1)
        cancel_btn = QPushButton(L("取消"))
        if self.mobile:
            cancel_btn.setMinimumHeight(46)
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton(L("保存设置"))
        save_btn.setObjectName("primary")
        save_btn.setDefault(True)
        if self.mobile:
            save_btn.setMinimumHeight(46)
            save_btn.setMinimumWidth(112)
        save_btn.clicked.connect(self._on_save)
        bl.addWidget(cancel_btn)
        bl.addWidget(save_btn)
        root.addWidget(bar)

        self.nav.currentRowChanged.connect(self._on_nav_changed)
        self.nav.setCurrentRow(max(0, min(self._initial_page, self.nav.count() - 1)))

    def _on_nav_changed(self, row: int) -> None:
        self.stack.setCurrentIndex(row)
        if self.mobile:
            try:
                from .mobile_ui import fade_in
                fade_in(self.stack.currentWidget(), 150)
            except Exception:  # noqa: BLE001
                pass

    def _wrap_scroll(self, w: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        if self.mobile:
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setWidget(w)
        sc.setStyleSheet("QScrollArea{background:transparent;} QScrollArea > QWidget > QWidget{background:transparent;}")
        return sc

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.mobile:
            scr = QApplication.primaryScreen()
            if scr is not None:
                g = scr.availableGeometry()
                if g.width() > 0 and g.height() > 0:
                    self.resize(g.width(), g.height())

    def _page(self) -> tuple[QWidget, QVBoxLayout]:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(4, 4, 10, 10)
        lay.setSpacing(10)
        return w, lay

    @staticmethod
    def _group(title: str) -> tuple[QGroupBox, QVBoxLayout]:
        g = QGroupBox(L(title))
        g.setStyleSheet("QGroupBox{font-weight:bold;border:1px solid #c9c9c9;border-radius:3px;margin-top:10px;padding-top:10px;background:#f8f8f8;}"
                        "QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 4px;}")
        lay = QVBoxLayout(g)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(7)
        return g, lay

    @staticmethod
    def _hint(text: str) -> QLabel:
        lb = QLabel(L(text))
        lb.setWordWrap(True)
        lb.setStyleSheet("color:#666666;")
        return lb

    @staticmethod
    def _check_grid(checks: list[QCheckBox], cols: int = 2) -> QGridLayout:
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        for i, c in enumerate(checks):
            grid.addWidget(c, i // cols, i % cols)
        for col in range(cols):
            grid.setColumnStretch(col, 1)
        return grid

    # ------------------------------------------------------------------ 页面 1 标签源
    def _page_sources(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "app", "标签源",
            "设置打开后的第一个页面。元数据、封面、歌词统一使用这一套源；可用“全选 / 取消选择”批量开关。"))

        row = QHBoxLayout()
        row.addWidget(QLabel(L("统一数据源")))
        combo = QComboBox()
        combo.addItem(L("按优先级多源互补（推荐）"), "auto")
        for sid in DEFAULT_SOURCE_ORDER:
            combo.addItem(SOURCE_NAMES[sid], sid)
        idx = combo.findData(self.settings.unified_source)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        row.addWidget(combo, 1)
        lay.addLayout(row)
        self.w["unified_source"] = combo

        g, gl = self._group("数据源列表")
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels([L("启用"), L("数据源"), L("可提供的字段")])
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setColumnWidth(0, 60)
        table.setColumnWidth(1, 170)
        table.horizontalHeader().setStretchLastSection(True)
        gl.addWidget(table)
        self.w["sources_table"] = table

        order = list(self.settings.source_order or DEFAULT_SOURCE_ORDER)
        for sid in DEFAULT_SOURCE_ORDER:
            if sid not in order:
                order.append(sid)
        self._source_rows = [(sid, SOURCE_NAMES[sid]) for sid in order]
        table.setRowCount(len(self._source_rows) + 1)
        for r, (sid, display) in enumerate(self._source_rows):
            it = QTableWidgetItem("")
            it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            it.setCheckState(Qt.Checked if self.settings.sources_enabled.get(sid, False) else Qt.Unchecked)
            table.setItem(r, 0, it)
            table.setItem(r, 1, QTableWidgetItem(display))
            table.setItem(r, 2, QTableWidgetItem(L(CAPABILITIES.get(sid, ""))))
        # LRCLIB 作为歌词源也放进同一张表
        lr = len(self._source_rows)
        it = QTableWidgetItem("")
        it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        it.setCheckState(Qt.Checked if self.settings.lyric_sources.get("lrclib", True) else Qt.Unchecked)
        table.setItem(lr, 0, it)
        table.setItem(lr, 1, QTableWidgetItem("LRCLIB 歌词库"))
        table.setItem(lr, 2, QTableWidgetItem(L(CAPABILITIES["lrclib"])))
        table.resizeRowsToContents()
        gl.addWidget(table)

        btns = QHBoxLayout()
        b_all = QPushButton(L("全选"))
        b_none = QPushButton(L("取消选择"))
        b_up = QPushButton(L("上移"))
        b_down = QPushButton(L("下移"))
        b_all.clicked.connect(lambda: self._set_all_sources(True))
        b_none.clicked.connect(lambda: self._set_all_sources(False))
        b_up.clicked.connect(lambda: self._move_source(-1))
        b_down.clicked.connect(lambda: self._move_source(1))
        for b in (b_all, b_none, b_up, b_down):
            btns.addWidget(b)
        btns.addStretch(1)
        gl.addLayout(btns)
        lay.addWidget(g)

        lay.addWidget(self._hint(
            "图片源不再单独拆分：封面来自上述同一组数据源。歌词获取顺序固定为——① 先使用标签源已匹配平台自带的歌词；② 再用“歌词下载”页中启用的歌词源兜底（QQ / 网易云 / 酷狗 / LRCLIB）。"))
        lay.addStretch(1)
        return w

    def _set_all_sources(self, state: bool) -> None:
        table: QTableWidget = self.w["sources_table"]
        for r in range(table.rowCount()):
            item = table.item(r, 0)
            if item:
                item.setCheckState(Qt.Checked if state else Qt.Unchecked)

    def _move_source(self, delta: int) -> None:
        table: QTableWidget = self.w["sources_table"]
        row = table.currentRow()
        meta_n = len(self._source_rows)
        if row < 0 or row >= meta_n:
            return
        nr = row + delta
        if nr < 0 or nr >= meta_n:
            return
        # 交换两行数据
        vals = []
        for r in (row, nr):
            vals.append((table.item(r, 0).checkState(), table.item(r, 1).text(),
                         table.item(r, 2).text(), self._source_rows[r]))
        for r, (chk, name, cap, sidpair) in zip((row, nr), (vals[1], vals[0])):
            table.item(r, 0).setCheckState(chk)
            table.item(r, 1).setText(name)
            table.item(r, 2).setText(cap)
            self._source_rows[r] = sidpair
        table.selectRow(nr)

    # ------------------------------------------------------------------ 页面 2 歌词下载
    def _page_lyrics(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "lyrics", "歌词下载",
            "只使用平台原版歌词与平台自带官方译文，不提供机器翻译和繁简转换；来源保持原样，按需整理格式。"))

        cb = QCheckBox(L("启用歌词下载"))
        cb.setChecked(bool(self.settings.lyrics_enabled))
        lay.addWidget(cb)
        self.w["lyrics_enabled"] = cb

        g_order, ol = self._group("歌词下载顺序")
        ol.addWidget(self._hint("① 标签源（已匹配平台自带的歌词）  →  ② 下方启用的歌词源"))
        self._lyric_rows = list(LYRIC_SOURCE_NAMES.items())
        lyric_checks: list[QCheckBox] = []
        for lid, name in self._lyric_rows:
            c = QCheckBox(name)
            c.setChecked(bool(self.settings.lyric_sources.get(lid, True)))
            self.w[f"lyric_src_{lid}"] = c
            lyric_checks.append(c)
        c_ow = QCheckBox(L("覆盖已存在的 .lrc"))
        c_ow.setChecked(bool(self.settings.lyric_overwrite))
        c_txt = QCheckBox(L("同时导出纯文本 .txt"))
        c_txt.setChecked(bool(self.settings.lyric_export_txt))
        if self.mobile:
            # 手机窄屏：歌词源与清理/覆盖选项纵向单列，避免两列长文案超出屏幕
            for c in lyric_checks:
                ol.addWidget(c)
            ol.addWidget(c_ow)
            ol.addWidget(c_txt)
        else:
            row = QHBoxLayout()
            for c in lyric_checks:
                row.addWidget(c)
            row.addStretch(1)
            ol.addLayout(row)
            row2 = QHBoxLayout()
            row2.addWidget(c_ow)
            row2.addWidget(c_txt)
            row2.addStretch(1)
            ol.addLayout(row2)
        self.w["lyric_overwrite"] = c_ow
        self.w["lyric_export_txt"] = c_txt
        lay.addWidget(g_order)

        g_fmt, fl = self._group("时间轴与清理")
        c_xx = QCheckBox(L("格式化时间轴（三位毫秒转两位毫秒）"))
        c_xx.setChecked(self.settings.lyric_normalize_time == "xx")
        if not self.mobile:
            fl.addWidget(c_xx)
        self.w["time_xx"] = c_xx
        c_rmts = QCheckBox(L("删除时间"))
        c_rmts.setChecked(bool(getattr(self.settings, "lyric_remove_timestamps", False)))
        c_blank = QCheckBox(L("删除空白文字的行"))
        c_blank.setChecked(bool(self.settings.lyric_remove_blank))
        c_meta = QCheckBox(L("删除头部标签"))
        c_meta.setChecked(bool(self.settings.lyric_strip_metadata))
        if self.mobile:
            fl.addWidget(c_xx)
            fl.addWidget(c_rmts)
            fl.addWidget(c_blank)
            fl.addWidget(c_meta)
        else:
            row3 = QHBoxLayout()
            for c in (c_rmts, c_blank, c_meta):
                row3.addWidget(c)
            row3.addStretch(1)
            fl.addLayout(row3)
        self.w["lyric_remove_timestamps"] = c_rmts
        self.w["lyric_remove_blank"] = c_blank
        self.w["lyric_strip_metadata"] = c_meta
        lay.addWidget(g_fmt)

        g_layout, ll = self._group("歌词格式")
        combo = QComboBox()
        layouts = [
            ("en_left", "歌词后接翻译词（单行兼容，默认）"),
            ("en_top", "第一行歌词，第二行翻译词"),
            ("zh_top", "上面翻译词，下面原词"),
            ("original_only", "仅原版歌词（不合并译文）"),
        ]
        for value, label in layouts:
            combo.addItem(L(label), value)
        idx = combo.findData(self.settings.lyric_layout)
        if idx < 0:
            # zh_left 等旧版值映射到单行兼容
            idx = combo.findData("en_left" if self.settings.lyric_layout != "original_only" else "original_only")
        combo.setCurrentIndex(max(0, idx))
        if self.mobile:
            ll.addWidget(QLabel(L("歌词格式")))
            ll.addWidget(combo)
        else:
            row4 = QHBoxLayout()
            row4.addWidget(QLabel(L("歌词格式")))
            row4.addWidget(combo, 1)
            ll.addLayout(row4)
        self.w["lyric_layout"] = combo
        ll.addWidget(self._hint(
            "说明：默认“歌词后接翻译词”为同一时间戳一行（英文原版 ｜ 中文译文），mpv.net 等播放器也能同时显示；"
            "双行格式需要播放器支持同一时间戳多行。平台没有官方译文时只保留原版歌词。"))
        lay.addWidget(g_layout)

        g_prev, pl = self._group("预览")
        plain = QPlainTextEdit()
        plain.setReadOnly(True)
        plain.setMinimumHeight(120 if self.mobile else 150)
        rich = QTextBrowser()
        rich.setMinimumHeight(120 if self.mobile else 150)
        if self.mobile:
            pl.addWidget(plain, 1)
            pl.addWidget(rich, 1)
        else:
            prev_row = QHBoxLayout()
            prev_row.addWidget(plain, 1)
            prev_row.addWidget(rich, 1)
            pl.addLayout(prev_row)
        pl.addWidget(self._hint("左侧：LRC 原文；右侧：双语排版效果预览。"))
        lay.addWidget(g_prev)
        self.w["lyric_plain_preview"] = plain
        self.w["lyric_rich_preview"] = rich

        for c in (c_xx, c_rmts, c_blank, c_meta):
            c.toggled.connect(self._update_lyric_preview)
        combo.currentIndexChanged.connect(self._update_lyric_preview)
        self._update_lyric_preview()
        lay.addStretch(1)
        return w

    def _update_lyric_preview(self) -> None:
        if self._building:
            return
        s = copy.deepcopy(self.settings)
        s.lyric_normalize_time = "xx" if self.w["time_xx"].isChecked() else "keep"
        s.lyric_remove_timestamps = self.w["lyric_remove_timestamps"].isChecked()
        s.lyric_remove_blank = self.w["lyric_remove_blank"].isChecked()
        s.lyric_strip_metadata = self.w["lyric_strip_metadata"].isChecked()
        s.lyric_layout = self.w["lyric_layout"].currentData() or "en_left"
        raw = ("[ti:3 Strikes]\n[ar:Terror Jr]\n[00:01.234]Don't call me\n"
               "[00:05.678]I love you more than words can say\n[00:10.000]Hold me")
        trans = "[00:01.234]别叫我\n[00:05.678]我爱你，胜过千言万语\n[00:10.000]抱着我"
        try:
            rendered = lyricmod.render_lyric(raw, s, translation=trans, log=None)
        except Exception:  # noqa: BLE001
            rendered = raw
        plain = self.w.get("lyric_plain_preview")
        rich = self.w.get("lyric_rich_preview")
        if isinstance(plain, QPlainTextEdit):
            plain.setPlainText(rendered)
        if isinstance(rich, QTextBrowser):
            lines = []
            for line in rendered.splitlines():
                if not line.strip():
                    continue
                import re
                m = re.match(r"^\[(\d+:\d+(?:\.\d+)?)\]\s*(.*)$", line)
                if not m or "｜" not in m.group(2):
                    esc = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    lines.append(f"<div style='margin:2px 0'>{esc}</div>")
                    continue
                left, right = m.group(2).split("｜", 1)
                left = left.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                right = right.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                lines.append(
                    f"<div style='margin:2px 0'><span style='color:#888;font-size:10px'>[{m.group(1)}]</span> "
                    f"<span style='font-size:13px'>{left.strip()}</span>"
                    f"<span style='font-size:11px;color:#666'> ｜ {right.strip()}</span></div>")
            rich.setHtml("".join(lines) or "<span style='color:#888'>（无内容）</span>")

    # ------------------------------------------------------------------ 页面 3 封面选项
    def _page_cover(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "cover", "封面选项",
            "设置封面搜索条件、内置图片压缩参数、编码、LRC 编码与保存位置。"))

        # (a)(b) 搜索条件
        g_search, sl = self._group("搜索条件")
        c_req = QCheckBox(L("标题或文件名（必选）"))
        c_req.setChecked(True)
        c_req.setEnabled(False)  # 必选且灰显
        c_req.setStyleSheet("QCheckBox{color:#666;}")
        sl.addWidget(c_req)
        row = QHBoxLayout()
        c_fn = QCheckBox(L("文件名"))
        c_fn.setChecked(bool(self.settings.cover_search_filename))
        c_ar = QCheckBox(L("艺术家"))
        c_ar.setChecked(bool(self.settings.cover_search_artist))
        c_al = QCheckBox(L("专辑"))
        c_al.setChecked(bool(self.settings.cover_search_album))
        for c in (c_fn, c_ar, c_al):
            row.addWidget(c)
        row.addStretch(1)
        sl.addLayout(row)
        sl.addWidget(self._hint("“标题或文件名”始终参与搜索，不可取消；后面可按需勾选文件名、艺术家、专辑，越精确命中越准。"))
        lay.addWidget(g_search)
        self.w["cover_search_filename"] = c_fn
        self.w["cover_search_artist"] = c_ar
        self.w["cover_search_album"] = c_al

        # (c) 内置图片设置：滑块 + 微软原生 Qt 编解码
        g_img, il = self._group("内置图片设置")
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel(L("大小限制")))
        sl_size = QSlider(Qt.Horizontal)
        sl_size.setRange(100, 10000)
        sl_size.setSingleStep(100)
        sl_size.setPageStep(500)
        sl_size.setValue(max(100, min(10000, int(self.settings.cover_max_kb))))
        val_size = QLabel(f"{sl_size.value()} KB")
        val_size.setObjectName("sliderValue")
        val_size.setFixedWidth(92 if self.mobile else 110)
        val_size.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        size_row.addWidget(sl_size, 1)
        size_row.addWidget(val_size)
        sl_size.valueChanged.connect(lambda v: val_size.setText(f"{v} KB"))
        il.addLayout(size_row)
        il.addWidget(self._hint("范围 100 KB — 10000 KB（10 MB）；默认 2000 KB。"))
        self.w["cover_max_kb"] = sl_size
        self.w["cover_max_kb_label"] = val_size

        res_row = QHBoxLayout()
        res_row.addWidget(QLabel(L("分辨率")))
        sl_res = QSlider(Qt.Horizontal)
        sl_res.setRange(300, 4000)
        sl_res.setSingleStep(10)
        sl_res.setPageStep(100)
        sl_res.setValue(max(300, min(4000, int(self.settings.cover_resolution))))
        val_res = QLabel(f"{sl_res.value()}×{sl_res.value()}")
        val_res.setObjectName("sliderValue")
        val_res.setFixedWidth(92 if self.mobile else 110)
        val_res.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        res_row.addWidget(sl_res, 1)
        res_row.addWidget(val_res)
        sl_res.valueChanged.connect(lambda v: val_res.setText(f"{v}×{v}"))
        il.addLayout(res_row)
        il.addWidget(self._hint("范围 300×300 — 4000×4000；默认 2000×2000。"))
        self.w["cover_resolution"] = sl_res
        self.w["cover_resolution_label"] = val_res

        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel(L("格式限制")))
        c_fmt = QComboBox()
        c_fmt.addItem(L("自动"), "auto")
        c_fmt.addItem(L("固定 JPG"), "jpg")
        idx = c_fmt.findData(self.settings.cover_format)
        c_fmt.setCurrentIndex(idx if idx >= 0 else 0)
        fmt_row.addWidget(c_fmt, 1)
        il.addLayout(fmt_row)
        self.w["cover_format"] = c_fmt
        lay.addWidget(g_img)

        # (d) 艺术家连接符
        g_art, al = self._group("艺术家连接符")
        row = QHBoxLayout()
        c_sep = QComboBox()
        for label, val in (("斜杠 /", " / "), ("顿号 、", "、"), ("分号 ;", "; ")):
            c_sep.addItem(L(label), val)
        idx = c_sep.findData(self.settings.artist_separator)
        if idx < 0:
            idx = c_sep.findData(self.settings.artist_separator.strip()) if self.settings.artist_separator.strip() in ("/", "、", ";") else 0
        c_sep.setCurrentIndex(max(0, idx))
        row.addWidget(QLabel(L("艺术家连接符")))
        row.addWidget(c_sep, 1)
        al.addLayout(row)
        lay.addWidget(g_art)
        self.w["artist_separator"] = c_sep

        # (e) ID3v2 / (f) LRC 编码
        g_enc, el = self._group("编码")
        grid = QGridLayout()
        grid.addWidget(QLabel(L("ID3v2 编码")), 0, 0)
        c_id3 = QComboBox()
        c_id3.addItem("ID3v2.4 UTF-8", "v24_utf8")
        c_id3.addItem("ID3v2.3 UTF-16", "v23_utf16")
        idx = c_id3.findData(self.settings.id3_plan)
        c_id3.setCurrentIndex(idx if idx >= 0 else 1)
        grid.addWidget(c_id3, 0, 1)
        grid.addWidget(QLabel(L("LRC 文件编码")), 1, 0)
        c_lrcenc = QComboBox()
        for enc in LYRIC_ENCODINGS:
            c_lrcenc.addItem(enc, enc)
        idx = c_lrcenc.findData(self.settings.lyric_encoding)
        c_lrcenc.setCurrentIndex(idx if idx >= 0 else 0)
        grid.addWidget(c_lrcenc, 1, 1)
        grid.setColumnStretch(1, 1)
        el.addLayout(grid)
        el.addWidget(self._hint("ID3v2.4 UTF-8 适合新设备；ID3v2.3 UTF-16 对新老播放器/车载兼容更好。FLAC / OGG 的元数据统一 UTF-8。"))
        lay.addWidget(g_enc)
        self.w["id3_plan"] = c_id3
        self.w["lyric_encoding"] = c_lrcenc

        # (g)(h)(i) LRC 保存目录 / 文件名 / 随标签保存
        g_save, sgl = self._group("歌词 LRC 保存")
        grid2 = QGridLayout()
        lbl_mode = QLabel(L("保存目录"))
        c_mode = QComboBox()
        c_mode.addItem(L("与歌曲目录相同"), "same")
        c_mode.addItem(L("自定义目录"), "custom")
        idx = c_mode.findData(self.settings.lyric_save_mode)
        c_mode.setCurrentIndex(idx if idx >= 0 else 0)
        ed_dir = QLineEdit(self.settings.lyric_save_dir or "")
        ed_dir.setPlaceholderText(L("自定义歌词保存目录"))
        btn_browse = QPushButton("…")
        btn_browse.setFixedWidth(44 if self.mobile else 34)
        btn_browse.setToolTip(L("选择保存目录"))
        lbl_fname = QLabel(L("文件名格式"))
        c_fname = QComboBox()
        c_fname.addItem(L("与歌曲文件名相同"), "same")
        c_fname.addItem(L("艺术家 - 标题"), "artist_title")
        c_fname.addItem(L("标题 - 艺术家"), "title_artist")
        idx = c_fname.findData(self.settings.lyric_filename_format)
        c_fname.setCurrentIndex(idx if idx >= 0 else 0)
        if self.mobile:
            # 手机窄屏：目录选择独占一行，避免四列并排溢出屏幕
            grid2.addWidget(lbl_mode, 0, 0)
            grid2.addWidget(c_mode, 0, 1)
            dir_row = QHBoxLayout()
            dir_row.setContentsMargins(0, 0, 0, 0)
            dir_row.setSpacing(6)
            dir_row.addWidget(ed_dir, 1)
            dir_row.addWidget(btn_browse)
            grid2.addLayout(dir_row, 1, 1)
            grid2.addWidget(lbl_fname, 2, 0)
            grid2.addWidget(c_fname, 2, 1)
        else:
            grid2.addWidget(lbl_mode, 0, 0)
            grid2.addWidget(c_mode, 0, 1)
            grid2.addWidget(ed_dir, 0, 2)
            grid2.addWidget(btn_browse, 0, 3)
            grid2.addWidget(lbl_fname, 1, 0)
            grid2.addWidget(c_fname, 1, 1, 1, 3)
        grid2.setColumnStretch(1, 1)

        def _browse_dir():
            if self.mobile:
                from .mobile_ui import choose_directory_mobile
                d = choose_directory_mobile(self, ed_dir.text(), L("选择保存目录"))
            else:
                d = QFileDialog.getExistingDirectory(self, L("选择保存目录"), ed_dir.text() or str(Path.home()))
            if d:
                ed_dir.setText(d)
                c_mode.setCurrentIndex(c_mode.findData("custom"))
        btn_browse.clicked.connect(_browse_dir)
        def _mode_changed():
            custom = c_mode.currentData() == "custom"
            ed_dir.setEnabled(custom)
            btn_browse.setEnabled(custom)
        c_mode.currentIndexChanged.connect(_mode_changed)
        _mode_changed()
        sgl.addLayout(grid2)
        c_lrc_with = QCheckBox(L("保存文件标签的同时保存歌词 LRC 文件"))
        c_lrc_with.setChecked(bool(self.settings.save_lrc_with_tags))
        sgl.addWidget(c_lrc_with)
        sgl.addWidget(self._hint("勾选后，“一键补全元数据 / 保存标签”默认同时把同名 .lrc 保存下来。"))
        lay.addWidget(g_save)
        self.w["lyric_save_mode"] = c_mode
        self.w["lyric_save_dir"] = ed_dir
        self.w["lyric_filename_format"] = c_fname
        self.w["save_lrc_with_tags"] = c_lrc_with
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------ 页面 4 一键补全
    def _page_auto(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "auto_all", "一键补全",
            "“一键补全元数据”会对全部歌曲执行：匹配歌名 / 歌手 / 专辑 / 年份 / 作词 / 作曲，写入音频标签、内嵌封面、另存封面与歌词，并按设置重命名或整理歌曲文件。"))
        g, gl = self._group("一键补全元数据")
        for key, text in (
            ("write_tags", "写入音频标签"),
            ("embed_cover", "内嵌封面"),
            ("export_cover_file", "默认将封面单独存文件夹"),
            ("export_lyrics_file", "默认保存 LRC 歌词为另存文件"),
            ("overwrite_cover_file", "覆盖封面保存"),
            ("overwrite_lyrics_file", "覆盖歌词保存"),
            ("fill_missing_only", "只补空字段（已有非空标签不覆盖）"),
        ):
            c = QCheckBox(L(text))
            c.setChecked(bool(getattr(self.settings, key)))
            self.w[key] = c
            gl.addWidget(c)
        # 缩进说明
        desc = QLabel(L(
            "封面文件夹固定使用音乐根目录下的 picture（无需手动指定文件夹名）；\n"
            "歌词文件夹固定使用音乐根目录下的 lyrics（无需手动指定文件夹名）。\n"
            "“覆盖封面保存 / 覆盖歌词保存”勾选时，遇到同名封面或歌词文件默认覆盖保存。\n"
            "选择“按歌手/专辑分文件夹”整理歌曲时，LRC 永远跟随歌曲文件走；picture 文件夹与歌手/专辑文件夹并列。"))
        desc.setStyleSheet("color:#555;background:#eef4fb;border:1px solid #c9d9ea;padding:8px;")
        desc.setWordWrap(True)
        gl.addWidget(desc)
        lay.addWidget(g)
        lay.addWidget(self._hint("工具栏里的单项按钮（写入封面 / 下载歌词 / 组合标签 / 提取封面）只处理选中的歌曲；“一键补全元数据”处理列表中的全部歌曲。"))
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------ 页面 5 重命名与整理
    def _page_rename(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "batch_edit", "重命名与整理",
            "识别出正确歌名/歌手后按模板重命名音频；可选择是否按歌手或专辑把歌曲文件分到不同文件夹。默认不整理文件。"))
        g, gl = self._group("文件重命名")
        c_ren = QCheckBox(L("识别成功后自动重命名音频文件"))
        c_ren.setChecked(bool(self.settings.rename_enabled))
        gl.addWidget(c_ren)
        grid = QGridLayout()
        lbl_rename = QLabel(L("文件重命名格式"))
        if self.mobile:
            grid.addWidget(lbl_rename, 0, 0, 1, 2)
        else:
            grid.addWidget(lbl_rename, 0, 0)
        self._rename_presets = [
            ("歌曲名 - 歌手", "{title} - {artist}"),
            ("歌手 - 歌曲名", "{artist} - {title}"),
            ("仅歌曲名", "{title}"),
            ("音轨号 - 歌曲名 - 歌手", "{track} - {title} - {artist}"),
            ("年份 - 专辑 - 歌曲名", "{year} - {album} - {title}"),
            ("自定义模板", "__custom__"),
        ]
        c_preset = QComboBox()
        for label, tpl in self._rename_presets:
            c_preset.addItem(L(label), tpl)
        cur_tpl = self.settings.rename_format or "{title} - {artist}"
        idx = c_preset.findData(cur_tpl)
        if idx < 0:
            idx = c_preset.findData("__custom__")
        c_preset.setCurrentIndex(max(0, idx))
        ed_tpl = QLineEdit(cur_tpl if idx == c_preset.findData("__custom__") else "")
        ed_tpl.setPlaceholderText("{title} - {artist}")
        if self.mobile:
            grid.addWidget(c_preset, 1, 0, 1, 2)
            grid.addWidget(ed_tpl, 2, 0, 1, 2)
            grid.setColumnStretch(1, 1)
        else:
            grid.addWidget(c_preset, 0, 1)
            grid.addWidget(ed_tpl, 0, 2)
            grid.setColumnStretch(1, 1)

        def _preset_changed():
            custom = c_preset.currentData() == "__custom__"
            ed_tpl.setEnabled(custom)
            if not custom:
                ed_tpl.setText(str(c_preset.currentData()))
        c_preset.currentIndexChanged.connect(_preset_changed)
        _preset_changed()
        gl.addLayout(grid)
        gl.addWidget(self._hint("可用占位符：{title} 歌名、{artist} 歌手、{album} 专辑、{year} 年份、{track} 音轨号、{disc} 碟号、{genre} 流派。\n默认“歌曲名 - 歌手”示例：原文件名“01.flac”，识别为周杰伦《青花瓷》后 → “青花瓷 - 周杰伦.flac”。重命名本身只改文件名；是否移动文件夹由下方“歌曲文件整理”决定。"))
        lay.addWidget(g)
        self.w["rename_enabled"] = c_ren
        self.w["rename_preset"] = c_preset
        self.w["rename_template"] = ed_tpl

        g2, gl2 = self._group("歌曲文件整理")
        c_org = QComboBox()
        c_org.addItem(L("不整理（歌曲留在原文件夹）"), "none")
        c_org.addItem(L("按歌手分文件夹"), "artist")
        c_org.addItem(L("按专辑分文件夹"), "album")
        idx = c_org.findData(self.settings.organize_songs)
        c_org.setCurrentIndex(idx if idx >= 0 else 0)
        if self.mobile:
            gl2.addWidget(QLabel(L("整理歌曲文件")))
            gl2.addWidget(c_org)
        else:
            row = QHBoxLayout()
            row.addWidget(QLabel(L("整理歌曲文件")))
            row.addWidget(c_org, 1)
            gl2.addLayout(row)
        gl2.addWidget(self._hint(
            "默认不整理。选择按歌手或按专辑后，音乐根目录下会生成对应文件夹并移动音频，例如：\n"
            "music/周杰伦/青花瓷 - 周杰伦.flac\n"
            "music/周深/大鱼 - 周深.flac\n"
            "LRC 文件永远跟随歌曲文件放在同一文件夹（同名）；若封面单独保存，会在音乐根目录下生成与歌手/专辑文件夹并列的 picture 文件夹：\n"
            "music/picture/青花瓷 - 周杰伦.jpg"))
        lay.addWidget(g2)
        self.w["organize_songs"] = c_org
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------ 页面 6 工作目录
    def _page_dirs(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "manage_workdir", "工作目录",
            "可添加并选择多个工作目录；每次启动自动加载上次使用的目录与勾选激活的目录。"))
        g, gl = self._group("已保存的工作目录")
        lst = QListWidget()
        lst.setMinimumHeight(220)
        for d in self.settings.work_dirs:
            lst.addItem(d)
        # 用图标/文字前缀表示当前激活目录
        for i in range(lst.count()):
            if lst.item(i).text() in self.settings.active_dirs:
                lst.item(i).setText("● " + lst.item(i).text())
        gl.addWidget(lst)
        b_add = QPushButton(L("添加目录..."))
        b_del = QPushButton(L("移除"))
        b_act = QPushButton(L("设为当前工作目录"))
        if self.mobile:
            btns = QGridLayout()
            btns.setHorizontalSpacing(8)
            btns.setVerticalSpacing(8)
            btns.addWidget(b_add, 0, 0)
            btns.addWidget(b_del, 0, 1)
            btns.addWidget(b_act, 1, 0, 1, 2)
            btns.setColumnStretch(0, 1)
            btns.setColumnStretch(1, 1)
            gl.addLayout(btns)
        else:
            row = QHBoxLayout()
            row.addWidget(b_add)
            row.addWidget(b_del)
            row.addWidget(b_act)
            row.addStretch(1)
            gl.addLayout(row)
        self.w["dirs_list"] = lst
        c_rec = QCheckBox(L("扫描子文件夹"))
        c_rec.setChecked(bool(self.settings.recursive))
        gl.addWidget(c_rec)
        self.w["recursive"] = c_rec

        def _plain_dirs() -> list[str]:
            return [lst.item(i).text().lstrip("● ").strip() for i in range(lst.count())]

        def _add_dir():
            if self.mobile:
                from .mobile_ui import choose_directory_mobile
                d = choose_directory_mobile(self, "", L("添加目录"))
            else:
                d = QFileDialog.getExistingDirectory(self, L("添加目录"), str(Path.home()))
            if not d:
                return
            if d not in _plain_dirs():
                lst.addItem(d)
                self.settings.work_dirs = _plain_dirs()

        def _del_dir():
            r = lst.currentRow()
            if r >= 0:
                d = lst.item(r).text().lstrip("● ").strip()
                lst.takeItem(r)
                self.settings.work_dirs = _plain_dirs()
                if d in self.settings.active_dirs:
                    self.settings.active_dirs = [x for x in self.settings.active_dirs if x != d]

        def _activate():
            r = lst.currentRow()
            if r < 0:
                return
            for i in range(lst.count()):
                lst.item(i).setText(lst.item(i).text().lstrip("● ").strip())
            d = lst.item(r).text().lstrip("● ").strip()
            lst.item(r).setText("● " + d)
            self.settings.active_dirs = [d]
            self.settings.last_work_dir = d

        b_add.clicked.connect(_add_dir)
        b_del.clicked.connect(_del_dir)
        b_act.clicked.connect(_activate)
        lay.addWidget(g)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------ 页面 7 性能与其他
    def _page_misc(self) -> QWidget:
        w, lay = self._page()
        lay.addWidget(PageHeader(
            "refresh", "性能与其他",
            "网络超时、并发处理数量与界面语言。"))
        g, gl = self._group("性能")
        sp_timeout = QSpinBox()
        sp_timeout.setRange(3, 60)
        sp_timeout.setSuffix(" s")
        sp_timeout.setValue(max(3, min(60, int(self.settings.source_timeout))))
        sp_workers = QSpinBox()
        sp_workers.setRange(1, 8)
        sp_workers.setValue(max(1, min(8, int(self.settings.max_workers))))
        if self.mobile:
            per = QGridLayout()
            per.setHorizontalSpacing(8)
            per.setVerticalSpacing(8)
            per.addWidget(QLabel(L("每个平台的超时时间：")), 0, 0)
            per.addWidget(sp_timeout, 0, 1)
            per.addWidget(QLabel(L("同时处理的文件数：")), 1, 0)
            per.addWidget(sp_workers, 1, 1)
            per.setColumnStretch(1, 1)
            gl.addLayout(per)
        else:
            row = QHBoxLayout()
            row.addWidget(QLabel(L("每个平台的超时时间：")))
            row.addWidget(sp_timeout)
            row.addSpacing(24)
            row.addWidget(QLabel(L("同时处理的文件数：")))
            row.addWidget(sp_workers)
            row.addStretch(1)
            gl.addLayout(row)
        lay.addWidget(g)
        self.w["source_timeout"] = sp_timeout
        self.w["max_workers"] = sp_workers

        g2, gl2 = self._group("界面语言")
        row2 = QHBoxLayout()
        row2.addWidget(QLabel(L("界面语言")))
        c_lang = QComboBox()
        c_lang.addItem("简体中文", "zh_CN")
        c_lang.addItem("繁體中文", "zh_TW")
        c_lang.addItem("English", "en_US")
        idx = c_lang.findData(self.settings.language)
        c_lang.setCurrentIndex(idx if idx >= 0 else 0)
        row2.addWidget(c_lang, 1)
        gl2.addLayout(row2)
        gl2.addWidget(self._hint("保存后主窗口菜单、工具栏、表头与设置窗口会立即切换到所选语言（英文模式下部分长说明仍保留中文）。"))
        lay.addWidget(g2)
        self.w["language"] = c_lang

        g3, gl3 = self._group("关于")
        support_text = ("支持 Android 手机（横竖屏自适应）· APK 运行版" if self.mobile else
                        "支持 Windows 10 / 11（x64）· 便携版 / 安装版，以及 Android APK 版")
        about = QLabel(
            f"Zero Auto Tagger v{APP_VERSION} · 音乐元数据工坊\n"
            f"作者邮箱：{AUTHOR_EMAIL}\n"
            "原生 Qt（PySide6 / C++）界面 · 多源元数据刮削 · 歌词与封面管理\n"
            + support_text + "\n"
            "自动更新：启动时检查 Gitee（优先）与 GitHub，发现新版本后提示版本号与更新内容"
        )
        about.setStyleSheet("color:#555;")
        about.setWordWrap(True)
        gl3.addWidget(about)
        lay.addWidget(g3)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------ 读写
    def _collect(self) -> None:
        s = self.settings
        # 标签源
        table: QTableWidget = self.w["sources_table"]
        order: list[str] = []
        for r, (sid, _) in enumerate(self._source_rows):
            item = table.item(r, 0)
            order.append(sid)
            s.sources_enabled[sid] = bool(item and item.checkState() == Qt.Checked)
        s.source_order = order
        lr_item = table.item(len(self._source_rows), 0)
        s.lyric_sources["lrclib"] = bool(lr_item and lr_item.checkState() == Qt.Checked)
        s.unified_source = str(self.w["unified_source"].currentData() or "auto")
        if s.unified_source != "auto":
            s.sources_enabled[s.unified_source] = True

        # 歌词
        s.lyrics_enabled = self.w["lyrics_enabled"].isChecked()
        for lid, _ in self._lyric_rows:
            s.lyric_sources[lid] = self.w[f"lyric_src_{lid}"].isChecked()
        s.lyric_overwrite = self.w["lyric_overwrite"].isChecked()
        s.lyric_export_txt = self.w["lyric_export_txt"].isChecked()
        s.lyric_normalize_time = "xx" if self.w["time_xx"].isChecked() else "keep"
        s.lyric_remove_timestamps = self.w["lyric_remove_timestamps"].isChecked()
        s.lyric_remove_blank = self.w["lyric_remove_blank"].isChecked()
        s.lyric_strip_metadata = self.w["lyric_strip_metadata"].isChecked()
        s.lyric_keep_headers = not s.lyric_strip_metadata
        s.lyric_layout = str(self.w["lyric_layout"].currentData() or "en_left")
        s.lyric_translate = "off"

        # 封面 & 编码 & LRC
        s.cover_search_filename = self.w["cover_search_filename"].isChecked()
        s.cover_search_artist = self.w["cover_search_artist"].isChecked()
        s.cover_search_album = self.w["cover_search_album"].isChecked()
        s.cover_max_kb = int(self.w["cover_max_kb"].value())
        s.cover_resolution = int(self.w["cover_resolution"].value())
        s.cover_format = str(self.w["cover_format"].currentData() or "auto")
        s.artist_separator = str(self.w["artist_separator"].currentData() or " / ")
        s.id3_plan = str(self.w["id3_plan"].currentData() or "v23_utf16")
        s.lyric_encoding = str(self.w["lyric_encoding"].currentData() or "UTF-8")
        s.lyric_save_mode = str(self.w["lyric_save_mode"].currentData() or "same")
        s.lyric_save_dir = self.w["lyric_save_dir"].text().strip()
        s.lyric_filename_format = str(self.w["lyric_filename_format"].currentData() or "same")
        s.save_lrc_with_tags = self.w["save_lrc_with_tags"].isChecked()

        # 一键补全
        for key in ("write_tags", "embed_cover", "export_cover_file", "export_lyrics_file",
                    "overwrite_cover_file", "overwrite_lyrics_file", "fill_missing_only"):
            setattr(s, key, self.w[key].isChecked())

        # 重命名与整理
        s.rename_enabled = self.w["rename_enabled"].isChecked()
        preset = str(self.w["rename_preset"].currentData() or "")
        if preset == "__custom__":
            s.rename_format = self.w["rename_template"].text().strip() or "{title} - {artist}"
        else:
            s.rename_format = preset or "{title} - {artist}"
        s.organize_songs = str(self.w["organize_songs"].currentData() or "none")

        # 工作目录
        lst: QListWidget = self.w["dirs_list"]
        s.work_dirs = [lst.item(i).text().lstrip("● ").strip() for i in range(lst.count())]
        s.active_dirs = [d for d in s.active_dirs if d in s.work_dirs]
        if not s.active_dirs and s.work_dirs:
            s.active_dirs = [s.work_dirs[0]]
        if s.active_dirs:
            s.last_work_dir = s.active_dirs[0]
        s.recursive = self.w["recursive"].isChecked()

        # 性能/语言
        s.source_timeout = int(self.w["source_timeout"].value())
        s.max_workers = int(self.w["max_workers"].value())
        s.language = str(self.w["language"].currentData() or "zh_CN")

    def _on_save(self) -> None:
        self._collect()
        if not any(self.settings.sources_enabled.values()):
            QMessageBox.warning(self, L("设置"), L("请至少启用一个元数据源。"))
            self.nav.setCurrentRow(0)
            return
        if self.settings.lyrics_enabled and not any(self.settings.lyric_sources.values()):
            QMessageBox.warning(self, L("设置"), L("已启用歌词下载，请至少保留一个歌词源。"))
            self.nav.setCurrentRow(1)
            return
        if self.settings.lyric_save_mode == "custom" and not self.settings.lyric_save_dir:
            QMessageBox.warning(self, L("设置"), L("请选择自定义歌词保存目录，或改回“与歌曲目录相同”。"))
            self.nav.setCurrentRow(2)
            return
        self.accept()

    def _reset_defaults(self) -> None:
        if QMessageBox.question(self, L("恢复默认"), L("恢复所有设置到默认值？工作目录列表会保留。")) != QMessageBox.Yes:
            return
        keep_dirs = list(self.settings.work_dirs)
        keep_active = list(self.settings.active_dirs)
        keep_lang = self.settings.language
        new = Settings()
        new.work_dirs = keep_dirs
        new.active_dirs = keep_active
        new.language = keep_lang
        self.settings = new
        # 重建界面最稳妥
        self._rebuild_ui()

    def _rebuild_ui(self) -> None:
        # 清理旧布局重画
        old = self.layout()
        if old is not None:
            tmp = QWidget()
            tmp.setLayout(old)
        self._building = True
        self.w = {}
        self._build()
        self._building = False
        self.setWindowTitle(self.windowTitle())