# -*- coding: utf-8 -*-
"""封面处理：按清晰度缩放 + 按大小上限压缩（Qt C++ 原生图像编解码，速度快、无额外依赖）。"""
from __future__ import annotations

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QColor, QImage, QPainter


def _mime(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:2] == b"\xff\xd8":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:3] == b"GIF":
        return "image/gif"
    return ""


def _encode(image: QImage, fmt: str, quality: int = 92) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.WriteOnly)
    try:
        if fmt.upper() == "PNG":
            image.save(buf, "PNG")
        else:
            image.save(buf, "JPEG", int(quality))
    finally:
        buf.close()
    return bytes(ba)


def _flat_rgb(image: QImage) -> QImage:
    """带透明通道的图先铺白底（JPEG 不支持透明）。"""
    if not image.hasAlphaChannel():
        return image
    canvas = QImage(image.width(), image.height(), QImage.Format_RGB32)
    canvas.fill(QColor(255, 255, 255))
    painter = QPainter(canvas)
    try:
        painter.drawImage(0, 0, image)
    finally:
        painter.end()
    return canvas


def _scaled(image: QImage, width: int, height: int) -> QImage:
    if width == image.width() and height == image.height():
        return image
    return image.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def process_cover(data: bytes, resolution: int = 1080, max_kb: int = 1000,
                  fmt: str = "auto") -> tuple[bytes, int, int]:
    """把封面限制在 resolution 像素以内、体积不超过 max_kb KB（1KB=1024字节）。

    返回 (图片字节, 宽, 高)。
    fmt="auto"：满足条件时保留原图/原格式；需要压缩时优先保持 PNG 原格式，超限再转 JPEG。
    fmt="jpg"：始终输出 JPEG。
    """
    if not data:
        return b"", 0, 0
    try:
        res = max(300, min(4000, int(resolution or 1080)))
    except Exception:  # noqa: BLE001
        res = 1080
    try:
        limit = max(100, min(10000, int(max_kb or 1000))) * 1024
    except Exception:  # noqa: BLE001
        limit = 1000 * 1024
    force_jpg = (fmt or "auto").lower() == "jpg"

    img = QImage()
    try:
        img.loadFromData(data)
    except Exception:  # noqa: BLE001
        img = QImage()
    if img.isNull() or img.width() <= 0 or img.height() <= 0:
        return data, 0, 0

    w, h = img.width(), img.height()
    mime = _mime(data)
    raw_ok = max(w, h) <= res and len(data) <= limit and bool(mime)
    if not force_jpg and raw_ok:
        return data, w, h

    if max(w, h) > res:
        scale = res / float(max(w, h))
        tw, th = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    else:
        tw, th = w, h
    scaled = _scaled(img, tw, th)

    # 自动模式：PNG 先尝试保持 PNG（透明通道不丢）
    if not force_jpg and mime == "image/png":
        png = _encode(scaled, "PNG")
        if png and len(png) <= limit:
            return png, scaled.width(), scaled.height()

    current = _flat_rgb(scaled)
    best = b""
    for quality in (95, 92, 86, 80, 72, 64, 55, 46, 38):
        out = _encode(current, "JPEG", quality)
        if out:
            best = out
            if len(out) <= limit:
                return out, current.width(), current.height()
    # 质量降到最低仍超上限：继续缩小尺寸再压
    for _ in range(16):
        nw = max(64, int(current.width() * 0.85))
        nh = max(64, int(current.height() * 0.85))
        if nw >= current.width() and nh >= current.height():
            break
        current = _flat_rgb(_scaled(current, nw, nh))
        out = _encode(current, "JPEG", 55)
        if out:
            best = out
            if len(out) <= limit:
                return out, current.width(), current.height()
        if current.width() <= 64:
            break
    return best or data, current.width(), current.height()