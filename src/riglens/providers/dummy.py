"""Deterministic demo provider (sine waves) used by --demo and the test suite."""

from __future__ import annotations

import math
import time

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


class DummyProvider(HardwareProvider):
    name = "demo"
    cache_ms = 0

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._start = time.monotonic()

    def build(self) -> list[Node]:
        root = Node(nid="demo", label="Demo Hardware", status="info")
        temps = root.add(Node(nid="demo.temps", label="Temperatures", status="info", icon_kind="temperature"))
        for idx in range(2):
            temps.add(
                Node(
                    nid=f"demo.temp{idx}",
                    label=f"Sensor {idx}",
                    kind=SensorKind.TEMPERATURE,
                    unit="°C",
                )
            )
        volts = root.add(Node(nid="demo.volts", label="Voltages", status="info", icon_kind="voltage"))
        for idx in range(3):
            volts.add(
                Node(nid=f"demo.volt{idx}", label=f"Voltage {idx}", kind=SensorKind.VOLTAGE, unit="V")
            )
        fans = root.add(Node(nid="demo.fans", label="Fans", status="info", icon_kind="fan"))
        for idx in range(2):
            fans.add(Node(nid=f"demo.fan{idx}", label=f"Fan #{idx}", kind=SensorKind.FAN, unit="RPM"))
        clocks = root.add(Node(nid="demo.clocks", label="Clocks", status="info", icon_kind="chip"))
        clocks.add(Node(nid="demo.clock", label="Core clock", kind=SensorKind.CLOCK, unit="MHz"))
        util = root.add(Node(nid="demo.util", label="Utilization", status="info", icon_kind="utilization"))
        util.add(Node(nid="demo.util0", label="Core #0", kind=SensorKind.UTILIZATION, unit="%"))
        return [root]

    def read(self) -> dict[str, float | None]:
        t = time.monotonic() - self._start
        return {
            "demo.temp0": 40 + 8 * math.sin(t / 3),
            "demo.temp1": 55 + 5 * math.sin(t / 5 + 1),
            "demo.volt0": 12.0 + 0.05 * math.sin(t / 2),
            "demo.volt1": 5.0 + 0.01 * math.sin(t / 4),
            "demo.volt2": 3.3 + 0.005 * math.sin(t / 6),
            "demo.fan0": 1200 + 200 * math.sin(t / 7),
            "demo.fan1": 900 + 100 * math.sin(t / 9),
            "demo.clock": 3600 + 400 * math.sin(t / 11),
            "demo.util0": 30 + 25 * math.sin(t / 2),
        }
