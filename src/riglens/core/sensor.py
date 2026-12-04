"""Sensor data model shared by every provider.

The identifiers mirror the sensor classes recovered from the analysed target
(``0x1000`` Voltages … ``0x13000`` Effective Clocks) so that ordering and
grouping follows the usual hardware-monitor layout.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterator


class SensorKind(str, Enum):
    TEMPERATURE = "temperature"
    VOLTAGE = "voltage"
    CURRENT = "current"
    POWER = "power"
    FAN = "fan"
    FAN_PWM = "fan_pwm"
    PUMP_PWM = "pump_pwm"
    WATER_LEVEL = "water_level"
    POSITION = "position"
    CAPACITY = "capacity"
    LEVEL = "level"
    COUNTER = "counter"
    UTILIZATION = "utilization"
    CLOCK = "clock"
    EFFECTIVE_CLOCK = "effective_clock"
    BANDWIDTH = "bandwidth"
    PERFORMANCE = "performance"
    NOISE = "noise"
    CASE_OPEN = "case_open"
    TEXT = "text"


# Observed in FUN_1401527b0 of the target: param_4 (sensor class) -> group label.
SENSOR_CLASS_LABELS: dict[int, str] = {
    0x1000: "Voltages",
    0x2000: "Temperatures",
    0x3000: "Fans",
    0x4000: "Currents",
    0x5000: "Powers",
    0x6000: "Fans PWM",
    0x7000: "Pumps PWM",
    0x8000: "Water Levels",
    0x9000: "Positions",
    0xA000: "Capacities",
    0xB000: "Case Open",
    0xC000: "Levels",
    0xD000: "Counters",
    0xE000: "Utilization",
    0x10000: "Speed",
    0x11000: "Performance",
    0x12000: "Noise",
    0x13000: "Effective Clocks",
}

# Default display order of the groups.
GROUP_ORDER = [
    "Temperatures",
    "Voltages",
    "Fans",
    "Fans PWM",
    "Pumps PWM",
    "Currents",
    "Powers",
    "Clocks",
    "Effective Clocks",
    "Utilization",
    "Capacities",
    "Levels",
    "Water Levels",
    "Positions",
    "Counters",
    "Speed",
    "Performance",
    "Noise",
    "Case Open",
]


@dataclass
class Node:
    """One row of the sensor tree."""

    nid: str
    label: str
    kind: SensorKind | None = None
    unit: str | None = None
    value: float | None = None
    minimum: float | None = None
    maximum: float | None = None
    children: list["Node"] = field(default_factory=list)
    status: str = "ok"  # ok | na | admin | error | info
    note: str = ""
    decimals: int = 1
    icon_kind: str | None = None  # glyph override for group rows ("disk", "gpu", "battery", …)
    admin_only: bool = False      # value only trustworthy with elevation (MSR/SMN/SMBus)

    def walk(self) -> Iterator["Node"]:
        yield self
        for child in self.children:
            yield from child.walk()

    def add(self, child: "Node") -> "Node":
        self.children.append(child)
        return child


def _fmt_number(value: float, decimals: int) -> str:
    if decimals <= 0:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:.{decimals}f}"


def format_value(node: Node, temp_unit: int = 0) -> str:
    """Render a value the way the grid columns expect it."""
    if node.status == "info":
        return ""
    if node.value is None:
        if node.status == "admin":
            return "N/A (admin)"
        if node.status == "error":
            return "N/A (erro)"
        return "N/A"

    value = node.value
    kind = node.kind

    if kind is SensorKind.TEMPERATURE:
        if temp_unit == 1:
            return f"{value * 9 / 5 + 32:.1f} °F"
        return f"{value:.1f} °C"
    if kind is SensorKind.VOLTAGE:
        return f"{value:+.3f} V"
    if kind is SensorKind.FAN:
        return f"{value:.0f} RPM"
    if kind is SensorKind.FAN_PWM or kind is SensorKind.PUMP_PWM:
        return f"{value:.0f} %"
    if kind in (SensorKind.CURRENT,):
        return f"{value:.2f} A"
    if kind is SensorKind.POWER:
        return f"{value:.2f} W"
    if kind in (SensorKind.CLOCK, SensorKind.EFFECTIVE_CLOCK):
        return f"{value:.0f} MHz"
    if kind is SensorKind.UTILIZATION:
        return f"{value:.0f} %"
    if kind is SensorKind.CAPACITY:
        return f"{value:.1f} GB"
    if kind is SensorKind.BANDWIDTH:
        return f"{value:.1f} GB/s"
    if kind is SensorKind.PERFORMANCE:
        return f"{value:,.0f}".replace(",", " ")
    if kind is SensorKind.NOISE:
        return f"{value:.1f} dB"
    if kind is SensorKind.LEVEL:
        return f"{value:.0f} %"
    if kind is SensorKind.WATER_LEVEL:
        return f"{value:.0f} %"
    if kind is SensorKind.CASE_OPEN:
        return "Aberto" if value >= 1 else "Fechado"
    return _fmt_number(value, node.decimals)
