# -*- coding: utf-8 -*-
"""矢量图标：用 Qt 原生 QPainter 绘制，不依赖外部图片文件；禁用态自动灰显。"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
)

BLUE = "#2f6fb3"
DARK = "#36536f"
GREEN = "#2e8b57"
ORANGE = "#d97706"
PURPLE = "#6b4fa0"
RED = "#b93a32"
GRAY = "#a9adb2"


def _pen(color: str, width: float = 4.0) -> QPen:
    pen = QPen(QColor(color))
    pen.setWidthF(width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _folder(p: QPainter, color: str, fill: str) -> None:
    path = QPainterPath()
    path.moveTo(7, 20)
    path.lineTo(26, 20)
    path.lineTo(31, 26)
    path.lineTo(57, 26)
    path.lineTo(57, 50)
    path.lineTo(7, 50)
    path.closeSubpath()
    p.setPen(_pen(color, 3.5))
    p.setBrush(QBrush(QColor(fill)))
    p.drawPath(path)


def _plus(p: QPainter, cx: float, cy: float, r: float, color: str, width: float = 4.5) -> None:
    p.setPen(_pen(color, width))
    p.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
    p.drawLine(QPointF(cx, cy - r), QPointF(cx, cy + r))


def _arrow_head(p: QPainter, tip: QPointF, direction: str, size: float, color: str) -> None:
    d = size
    if direction == "right":
        pts = [tip, QPointF(tip.x() - d, tip.y() - d * 0.65), QPointF(tip.x() - d, tip.y() + d * 0.65)]
    elif direction == "left":
        pts = [tip, QPointF(tip.x() + d, tip.y() - d * 0.65), QPointF(tip.x() + d, tip.y() + d * 0.65)]
    elif direction == "down":
        pts = [tip, QPointF(tip.x() - d * 0.65, tip.y() - d), QPointF(tip.x() + d * 0.65, tip.y() - d)]
    else:
        pts = [tip, QPointF(tip.x() - d * 0.65, tip.y() + d), QPointF(tip.x() + d * 0.65, tip.y() + d)]
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(color)))
    p.drawPolygon(QPolygonF(pts))


def _draw_icon(p: QPainter, name: str, color: str, accent: str) -> None:
    if name == "change_workdir":
        _folder(p, color, "#e8f1fb")
        p.setPen(_pen(accent, 4))
        p.drawLine(QPointF(20, 38), QPointF(40, 38))
        _arrow_head(p, QPointF(45, 38), "right", 9, accent)
    elif name == "manage_workdir":
        _folder(p, color, "#e8f1fb")
        # 小齿轮
        p.setPen(_pen(accent, 3.2))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QPointF(42, 40), 8.5, 8.5)
        p.drawEllipse(QPointF(42, 40), 3.0, 3.0)
        for y in (30, 50):
            p.drawLine(QPointF(42, y - 2), QPointF(42, y + 2))
        for x in (32, 52):
            p.drawLine(QPointF(x - 2, 40), QPointF(x + 2, 40))
    elif name == "add_workdir":
        _folder(p, color, "#e8f1fb")
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QPointF(44, 40), 10, 10)
        _plus(p, 44, 40, 5.5, accent, 4)
    elif name == "add_file":
        path = QPainterPath()
        path.moveTo(15, 8)
        path.lineTo(38, 8)
        path.lineTo(50, 20)
        path.lineTo(50, 56)
        path.lineTo(15, 56)
        path.closeSubpath()
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawPath(path)
        p.drawLine(QPointF(38, 8), QPointF(38, 20))
        p.drawLine(QPointF(38, 20), QPointF(50, 20))
        _plus(p, 32, 39, 8, accent, 4.5)
    elif name == "save":
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#dbeafe")))
        p.drawRoundedRect(QRectF(10, 10, 44, 44), 5, 5)
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawRect(QRectF(19, 10, 23, 15))
        p.drawRect(QRectF(18, 34, 28, 20))
        p.setPen(_pen(accent, 3))
        p.drawLine(QPointF(25, 38), QPointF(39, 38))
        p.drawLine(QPointF(25, 45), QPointF(39, 45))
    elif name == "clear":
        # 标签形状 + 叉号
        path = QPainterPath()
        path.moveTo(10, 24)
        path.lineTo(28, 10)
        path.lineTo(52, 10)
        path.lineTo(52, 42)
        path.lineTo(28, 54)
        path.lineTo(10, 40)
        path.closeSubpath()
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#fff1f0")))
        p.drawPath(path)
        p.setPen(_pen(accent, 4))
        p.drawLine(QPointF(23, 24), QPointF(39, 40))
        p.drawLine(QPointF(39, 24), QPointF(23, 40))
    elif name == "undo":
        p.setPen(_pen(accent, 5))
        path = QPainterPath()
        path.moveTo(22, 27)
        path.cubicTo(40, 15, 56, 27, 50, 42)
        path.cubicTo(46, 52, 32, 54, 24, 49)
        p.drawPath(path)
        _arrow_head(p, QPointF(13, 27), "left", 11, accent)
        p.drawLine(QPointF(13, 27), QPointF(26, 27))
        p.setPen(_pen(accent, 4.5))
        p.drawLine(QPointF(13, 27), QPointF(26, 27))
    elif name == "select_all":
        for r in range(3):
            for c in range(3):
                x, y = 10 + c * 15, 10 + r * 15
                p.setPen(_pen(color, 2.4))
                p.setBrush(QBrush(QColor("#dbeafe")))
                p.drawRoundedRect(QRectF(x, y, 11, 11), 2, 2)
        p.setPen(_pen(GREEN, 4.5))
        p.drawLine(QPointF(30, 47), QPointF(38, 55))
        p.drawLine(QPointF(38, 55), QPointF(55, 35))
    elif name == "deselect":
        for r in range(3):
            for c in range(3):
                x, y = 10 + c * 15, 10 + r * 15
                p.setPen(_pen(color, 2.4))
                p.setBrush(QBrush(QColor("#f3f4f6")))
                p.drawRoundedRect(QRectF(x, y, 11, 11), 2, 2)
        p.setPen(_pen(RED, 4.5))
        p.drawLine(QPointF(33, 35), QPointF(53, 55))
        p.drawLine(QPointF(53, 35), QPointF(33, 55))
    elif name == "refresh":
        p.setBrush(Qt.NoBrush)
        p.setPen(_pen(accent, 5))
        p.drawArc(QRectF(12, 12, 40, 40), 35 * 16, 140 * 16)
        p.drawArc(QRectF(12, 12, 40, 40), 215 * 16, 140 * 16)
        _arrow_head(p, QPointF(51, 24), "down", 9, accent)
        _arrow_head(p, QPointF(13, 40), "up", 9, accent)
    elif name == "cover":
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawRoundedRect(QRectF(8, 12, 44, 38), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#9cc4e8")))
        p.drawEllipse(QPointF(42, 23), 5, 5)
        p.setBrush(QBrush(QColor("#7fb069")))
        p.drawPolygon(QPolygonF([QPointF(13, 44), QPointF(26, 29), QPointF(36, 40),
                                 QPointF(42, 34), QPointF(51, 44)]))
        p.setPen(_pen(accent, 3.5))
        p.drawLine(QPointF(46, 42), QPointF(46, 56))
        p.drawLine(QPointF(46, 56), QPointF(56, 46))
    elif name == "lyrics":
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawRoundedRect(QRectF(12, 8, 36, 46), 4, 4)
        p.setPen(_pen(accent, 3.2))
        for y in (21, 30, 39):
            p.drawLine(QPointF(20, y), QPointF(39, y))
        # 音符
        p.setPen(_pen(PURPLE, 3.8))
        p.drawLine(QPointF(42, 32), QPointF(42, 15))
        p.drawLine(QPointF(42, 15), QPointF(53, 13))
        p.setBrush(QBrush(QColor(PURPLE)))
        p.drawEllipse(QPointF(38, 47), 5, 4)
    elif name == "batch_edit":
        p.setPen(_pen(color, 3.6))
        for y, x in ((17, 24), (31, 42), (45, 18)):
            p.drawLine(QPointF(9, y), QPointF(55, y))
            p.setPen(_pen(accent, 3.0))
            p.setBrush(QBrush(QColor("#ffffff")))
            p.drawEllipse(QPointF(x, y), 5.5, 5.5)
            p.setPen(_pen(color, 3.6))
    elif name == "auto_all":
        # 魔棒 + 星光
        p.setPen(_pen(accent, 5))
        p.drawLine(QPointF(14, 52), QPointF(42, 24))
        p.setPen(_pen(color, 4))
        p.drawLine(QPointF(38, 20), QPointF(48, 30))
        for cx, cy, r in ((47, 13, 6), (54, 43, 4), (18, 18, 4)):
            _plus(p, cx, cy, r, ORANGE, 3.2)
            p.setPen(_pen(ORANGE, 2.6))
            p.drawLine(QPointF(cx - r * 0.6, cy - r * 0.6), QPointF(cx + r * 0.6, cy + r * 0.6))
            p.drawLine(QPointF(cx - r * 0.6, cy + r * 0.6), QPointF(cx + r * 0.6, cy - r * 0.6))
    elif name == "extract_cover":
        p.setPen(_pen(color, 3.5))
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawRoundedRect(QRectF(8, 10, 34, 30), 4, 4)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#7fb069")))
        p.drawPolygon(QPolygonF([QPointF(12, 36), QPointF(21, 24), QPointF(28, 32),
                                 QPointF(32, 28), QPointF(38, 36)]))
        p.setPen(_pen(accent, 4.2))
        p.drawLine(QPointF(46, 26), QPointF(46, 53))
        _arrow_head(p, QPointF(46, 57), "down", 9, accent)
    elif name == "app":
        # 应用主图标：蓝色圆角方块 + 白色 Z + 浅蓝音符 + 绿色对勾徽章
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#2f6fb3")))
        p.drawRoundedRect(QRectF(4, 4, 56, 56), 13, 13)
        # 顶部高光（裁剪在圆角方块内）
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(4, 4, 56, 56), 13, 13)
        p.save()
        p.setClipPath(clip)
        p.setBrush(QBrush(QColor("#4f93d1")))
        p.drawRect(QRectF(4, 4, 56, 24))
        p.restore()
        # 白色 Z（Zero 标识）
        z = QPainterPath()
        z.moveTo(16, 17); z.lineTo(42, 17); z.lineTo(42, 24)
        z.lineTo(27, 40); z.lineTo(45, 40); z.lineTo(45, 47)
        z.lineTo(18, 47); z.lineTo(18, 40); z.lineTo(33, 24)
        z.lineTo(16, 24); z.closeSubpath()
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawPath(z)
        # 右上角小音符
        p.setPen(_pen("#dbeafe", 2.6))
        p.drawLine(QPointF(52, 15), QPointF(52, 27))
        p.drawLine(QPointF(52, 15), QPointF(58, 17))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#dbeafe")))
        p.drawEllipse(QPointF(49.5, 28), 3.6, 2.8)
        # 右下角绿色对勾徽章
        p.setBrush(QBrush(QColor("#ffffff")))
        p.drawEllipse(QPointF(48, 48), 11, 11)
        p.setBrush(QBrush(QColor("#2e8b57")))
        p.drawEllipse(QPointF(48, 48), 9.3, 9.3)
        p.setPen(_pen("#ffffff", 3.0))
        p.drawLine(QPointF(43.2, 48), QPointF(46.8, 51.6))
        p.drawLine(QPointF(46.8, 51.6), QPointF(53.5, 44))


def make_icon(name: str, size: int = 28) -> QIcon:
    icon = QIcon()
    for mode, color, accent in (
        (QIcon.Normal, BLUE, DARK),
        (QIcon.Active, BLUE, DARK),
        (QIcon.Selected, BLUE, DARK),
        (QIcon.Disabled, GRAY, GRAY),
    ):
        px = max(16, int(size * 2))
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.scale(px / 64.0, px / 64.0)
        _draw_icon(painter, name, color, accent)
        painter.end()
        icon.addPixmap(pm, mode)
    return icon


def app_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(sz, sz)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.scale(sz / 64.0, sz / 64.0)
        _draw_icon(painter, "app", "#2f6fb3", "#2e8b57")
        painter.end()
        icon.addPixmap(pm)
    return icon


def app_pixmap(size: int = 256) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.scale(size / 64.0, size / 64.0)
    _draw_icon(painter, "app", "#2f6fb3", "#2e8b57")
    painter.end()
    return pm