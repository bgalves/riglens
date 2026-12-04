"""Battery / UPS provider using GetSystemPowerStatus."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


class _PowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", wintypes.BYTE),
        ("BatteryFlag", wintypes.BYTE),
        ("BatteryLifePercent", wintypes.BYTE),
        ("SystemStatusFlag", wintypes.BYTE),
        ("BatteryLifeTime", wintypes.DWORD),
        ("BatteryFullLifeTime", wintypes.DWORD),
    ]


class BatteryProvider(HardwareProvider):
    name = "battery"
    cache_ms = 2000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._has_battery = False
        self._group: Node | None = None

    def probe(self) -> bool:
        status = _PowerStatus()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return False
        # BatteryFlag 128 == no system battery, 255 == unknown
        self._has_battery = status.BatteryFlag not in (128, 255)
        if not self._has_battery:
            self.reason = "sem bateria (desktop)"
        return True

    def build(self) -> list[Node]:
        group = Node(nid="battery", label="Battery", status="info", icon_kind="battery")
        self._group = group
        if not self._has_battery:
            group.add(Node(nid="battery.none", label="Sem bateria", status="na"))
            return [group]

        group.add(
            Node(
                nid="battery.level",
                label="Carga",
                kind=SensorKind.LEVEL,
                unit="%",
                decimals=0,
            )
        )
        group.add(
            Node(
                nid="battery.ac",
                label="Alimentação AC",
                kind=SensorKind.CASE_OPEN,
                decimals=0,
            )
        )
        return [group]

    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        if not self._has_battery:
            return values
        status = _PowerStatus()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return values
        if status.BatteryLifePercent != 255:
            values["battery.level"] = float(status.BatteryLifePercent)
        values["battery.ac"] = 1.0 if status.ACLineStatus == 1 else 0.0
        return values
