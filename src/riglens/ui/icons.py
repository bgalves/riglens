"""Icons drawn in code — own artwork, one glyph per sensor category.

No bitmap is copied from any third-party application: every icon is painted
from scratch with QPainter primitives so the tree has the same visual language
(16x16, one glyph per category, same colour roles) without reusing artwork.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from ..core.sensor import SensorKind
from .theme import KIND_COLORS

SIZE = 16
_cache: dict[str, QIcon] = {}


def _pen(colour: QColor, width: float = 1.4) -> QPen:
    pen = QPen(colour)
    pen.setWidthF(width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _base(colour: QColor) -> tuple[QPainter, QPixmap]:
    pix = QPixmap(SIZE, SIZE)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(_pen(colour))
    painter.setBrush(Qt.NoBrush)
    return painter, pix


def _thermometer(p: QPainter, colour: QColor) -> None:
    p.drawLine(QPointF(7, 3), QPointF(7, 9))
    p.setBrush(QBrush(colour))
    p.drawEllipse(QRectF(4.6, 8.6, 4.8, 4.8))
    p.drawLine(QPointF(10, 3.6), QPointF(10, 6))
    p.drawLine(QPointF(10, 8), QPointF(10, 10.4))


def _volt(p: QPainter, colour: QColor) -> None:
    path = QPainterPath()
    path.moveTo(9.2, 2.4)
    path.lineTo(5.0, 8.6)
    path.lineTo(7.8, 8.6)
    path.lineTo(6.6, 13.6)
    path.lineTo(11.0, 7.2)
    path.lineTo(8.2, 7.2)
    path.closeSubpath()
    p.drawPath(path)


def _fan(p: QPainter, colour: QColor) -> None:
    p.drawEllipse(QRectF(6.4, 6.4, 3.2, 3.2))
    for angle in (0, 120, 240):
        p.save()
        p.translate(8, 8)
        p.rotate(angle)
        p.drawArc(QRectF(-5.4, -2.2, 5.4, 4.4), 20 * 16, 140 * 16)
        p.restore()


def _current(p: QPainter, colour: QColor) -> None:
    p.drawLine(QPointF(3, 6), QPointF(13, 6))
    p.drawLine(QPointF(3, 10), QPointF(13, 10))
    p.drawLine(QPointF(7.4, 8), QPointF(8.6, 8))


def _power(p: QPainter, colour: QColor) -> None:
    p.drawEllipse(QRectF(3, 3, 10, 10))
    p.drawLine(QPointF(8, 3.6), QPointF(8, 8))
    p.drawLine(QPointF(8, 8), QPointF(10.6, 10))


def _pwm(p: QPainter, colour: QColor) -> None:
    path = QPainterPath()
    path.moveTo(2.4, 10.6)
    path.lineTo(5.4, 10.6)
    path.lineTo(7.0, 4.4)
    path.lineTo(9.0, 12.0)
    path.lineTo(10.6, 7.4)
    path.lineTo(13.6, 7.4)
    p.drawPath(path)


def _capacity(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(5, 3.2, 6, 9.6), 1.2, 1.2)
    p.drawLine(QPointF(6.8, 1.8), QPointF(9.2, 1.8))
    p.setBrush(QBrush(colour))
    p.drawRect(QRectF(6.0, 8.0, 4.0, 4.4))


def _level(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(3, 4, 10, 8), 1.6, 1.6)
    p.setBrush(QBrush(colour))
    p.drawRect(QRectF(4.4, 5.4, 4.4, 5.2))


def _counter(p: QPainter, colour: QColor) -> None:
    for y in (4.6, 8.0, 11.4):
        p.drawLine(QPointF(3.4, y), QPointF(9.2, y))
    p.drawLine(QPointF(11.4, 3.6), QPointF(11.4, 9.0))
    p.drawLine(QPointF(9.6, 7.2), QPointF(11.4, 9.0))
    p.drawLine(QPointF(13.2, 7.2), QPointF(11.4, 9.0))


def _chip(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(4, 4, 8, 8), 1.2, 1.2)
    p.drawRect(QRectF(6.4, 6.4, 3.2, 3.2))
    for offset in (5.0, 8.0, 11.0):
        p.drawLine(QPointF(offset, 1.8), QPointF(offset, 4))
        p.drawLine(QPointF(offset, 12), QPointF(offset, 14.2))


def _disk(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(2.6, 4.2, 10.8, 7.6), 1.4, 1.4)
    p.setBrush(QBrush(colour))
    p.drawEllipse(QRectF(10.4, 6.6, 2.0, 2.0))


def _gpu(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(2.4, 5.0, 11.2, 6.0), 1.2, 1.2)
    p.setBrush(QBrush(colour))
    p.drawEllipse(QRectF(9.4, 6.6, 2.8, 2.8))
    p.drawLine(QPointF(4.2, 11.0), QPointF(4.2, 13.4))


def _wave(p: QPainter, colour: QColor) -> None:
    for x, height in ((4.0, 3.0), (8.0, 6.4), (12.0, 2.0)):
        p.drawLine(QPointF(x, 8 - height / 2), QPointF(x, 8 + height / 2))


def _percent(p: QPainter, colour: QColor) -> None:
    p.drawEllipse(QRectF(3, 3, 3.0, 3.0))
    p.drawEllipse(QRectF(10, 10, 3.0, 3.0))
    p.drawLine(QPointF(11.4, 4.4), QPointF(4.6, 11.6))


def _battery(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(2.4, 5.0, 10.4, 6.0), 1.4, 1.4)
    p.drawRect(QRectF(12.8, 6.8, 1.4, 2.4))
    p.setBrush(QBrush(colour))
    p.drawRect(QRectF(3.6, 6.2, 3.4, 3.6))


def _case(p: QPainter, colour: QColor) -> None:
    p.drawRoundedRect(QRectF(2.6, 3.0, 10.8, 10.0), 1.4, 1.4)
    p.drawLine(QPointF(2.6, 6.4), QPointF(13.4, 6.4))
    p.drawLine(QPointF(6.4, 6.4), QPointF(6.4, 13.0))


def _text(p: QPainter, colour: QColor) -> None:
    p.drawLine(QPointF(4.0, 4.6), QPointF(12.0, 4.6))
    p.drawLine(QPointF(8.0, 4.6), QPointF(8.0, 11.4))
    p.drawLine(QPointF(6.2, 11.4), QPointF(9.8, 11.4))


_DRAWERS = {
    SensorKind.TEMPERATURE: _thermometer,
    SensorKind.VOLTAGE: _volt,
    SensorKind.FAN: _fan,
    SensorKind.CURRENT: _current,
    SensorKind.POWER: _power,
    SensorKind.FAN_PWM: _pwm,
    SensorKind.PUMP_PWM: _pwm,
    SensorKind.WATER_LEVEL: _level,
    SensorKind.POSITION: _counter,
    SensorKind.CAPACITY: _capacity,
    SensorKind.LEVEL: _level,
    SensorKind.COUNTER: _counter,
    SensorKind.UTILIZATION: _percent,
    SensorKind.CLOCK: _chip,
    SensorKind.EFFECTIVE_CLOCK: _chip,
    SensorKind.BANDWIDTH: _wave,
    SensorKind.PERFORMANCE: _percent,
    SensorKind.NOISE: _wave,
    SensorKind.CASE_OPEN: _case,
    SensorKind.TEXT: _text,
}


_EXTRA = {
    "disk": _disk,
    "gpu": _gpu,
    "battery": _battery,
    "chip": _chip,
    "noise": _wave,
}


def icon_for(kind: SensorKind | str) -> QIcon:
    key = kind.value if isinstance(kind, SensorKind) else str(kind)
    cached = _cache.get(key)
    if cached is not None:
        return cached

    colour = QColor(KIND_COLORS.get(key, "#8d99ae" if key not in _EXTRA else "#7f8c8d"))
    painter, pix = _base(colour)
    drawer = _EXTRA.get(key)
    if drawer is None and key in SensorKind._value2member_map_:
        drawer = _DRAWERS.get(SensorKind(key))
    (drawer or _text)(painter, colour)
    painter.end()

    icon = QIcon(pix)
    _cache[key] = icon
    return icon


def app_icon() -> QIcon:
    """Application icon drawn from scratch (chip outline)."""
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, True)
    colour = QColor("#3f88c5")
    painter.setPen(_pen(colour, 4.0))
    painter.drawRoundedRect(QRectF(12, 12, 40, 40), 6, 6)
    painter.drawRect(QRectF(24, 24, 16, 16))
    for offset in (22.0, 32.0, 42.0):
        painter.drawLine(QPointF(offset, 6), QPointF(offset, 12))
        painter.drawLine(QPointF(offset, 52), QPointF(offset, 58))
        painter.drawLine(QPointF(6, offset), QPointF(12, offset))
        painter.drawLine(QPointF(52, offset), QPointF(58, offset))
    painter.end()
    return QIcon(pix)
