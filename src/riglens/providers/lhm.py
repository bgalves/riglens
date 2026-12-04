"""LibreHardwareMonitor / OpenHardwareMonitor WMI provider.

These are independent open-source monitors that install and run their *own*
signed kernel driver. RigLens only reads their published WMI namespace — it ships
no driver and copies no code from them.

Namespaces tried, in order: ``root/LibreHardwareMonitor`` then
``root/OpenHardwareMonitor``. If neither is present the provider is simply
unavailable, and the UI shows ``N/A``.
"""

from __future__ import annotations

import json
import subprocess

from ..core import pawnio
from ..core.elevate import is_admin
from ..core.sensor import Node, SensorKind
from .base import HardwareProvider

NAMESPACES = ["root/LibreHardwareMonitor", "root/OpenHardwareMonitor"]

TYPE_MAP: dict[str, tuple[SensorKind, str, str, int]] = {
    "Temperature": (SensorKind.TEMPERATURE, "Temperatures", "°C", 1),
    "Voltage": (SensorKind.VOLTAGE, "Voltages", "V", 3),
    "Fan": (SensorKind.FAN, "Fans", "RPM", 0),
    "Control": (SensorKind.FAN_PWM, "Fans PWM", "%", 0),
    "Current": (SensorKind.CURRENT, "Currents", "A", 2),
    "Power": (SensorKind.POWER, "Powers", "W", 2),
    "Clock": (SensorKind.CLOCK, "Clocks", "MHz", 0),
    "Load": (SensorKind.UTILIZATION, "Utilization", "%", 0),
    "Level": (SensorKind.LEVEL, "Levels", "%", 0),
    "Data": (SensorKind.CAPACITY, "Capacities", "GB", 2),
    "Throughput": (SensorKind.BANDWIDTH, "Bandwidth", "MB/s", 2),
    "SmallData": (SensorKind.COUNTER, "Counters", "", 0),
}


def _query(namespace: str, cls: str) -> list[dict]:
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        f"Get-CimInstance -Namespace {namespace} -ClassName {cls} "
        "| Select-Object * | ConvertTo-Json -Depth 3",
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=20, creationflags=0x08000000
        )
        text = out.stdout.strip()
        if not text:
            return []
        data = json.loads(text)
        return data if isinstance(data, list) else [data]
    except Exception:  # pragma: no cover - host dependent
        return []


class LhmProvider(HardwareProvider):
    name = "lhm"
    cache_ms = 2000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._namespace: str | None = None
        self._nodes: dict[str, Node] = {}

    # ------------------------------------------------------------------ probe
    def probe(self) -> bool:
        if not pawnio.driver_present():
            self.reason = "driver PawnIO ausente — LHM não publica sensores de CPU"
            return False
        for namespace in NAMESPACES:
            rows = _query(namespace, "Sensor")
            if rows:
                self._namespace = namespace
                return True
        self.reason = (
            "LibreHardwareMonitor/HWiNFO não detetado — sem CPU temp/volt/fans "
            "(sem driver não há leitura de MSR/SMBus)"
        )
        return False

    # ------------------------------------------------------------------ build
    def build(self) -> list[Node]:
        if self._namespace is None:
            return []
        hardware = {row.get("Identifier"): row.get("Name") for row in _query(self._namespace, "Hardware")}

        groups: dict[str, Node] = {}
        for row in _query(self._namespace, "Sensor"):
            sensor_type = str(row.get("SensorType") or "")
            mapping = TYPE_MAP.get(sensor_type)
            if mapping is None:
                continue
            kind, group_label, unit, decimals = mapping

            parent_id = str(row.get("Parent") or row.get("Identifier") or "")
            hw_name = hardware.get(parent_id) or parent_id or "Hardware"
            group = groups.get(parent_id)
            if group is None:
                group = Node(nid=f"lhm:{parent_id}", label=str(hw_name), status="info",
                             icon_kind=self._icon_for_group(hw_name))
                groups[parent_id] = group

            sub = group.children
            leaf_group = next((child for child in sub if child.label == group_label), None)
            if leaf_group is None:
                leaf_group = group.add(Node(nid=f"lhm:{parent_id}:{group_label}", label=group_label,
                                            status="info"))
            needs_admin = kind in (SensorKind.TEMPERATURE, SensorKind.VOLTAGE, SensorKind.POWER,
                                   SensorKind.FAN, SensorKind.FAN_PWM) and not is_admin()
            node = leaf_group.add(
                Node(
                    nid=f"lhm:{row.get('Identifier')}",
                    label=str(row.get("Name") or "Sensor"),
                    kind=kind,
                    unit=unit,
                    decimals=decimals,
                    status="admin" if needs_admin else "ok",
                    admin_only=needs_admin,
                )
            )
            self._nodes[node.nid] = node
        return list(groups.values())

    @staticmethod
    def _icon_for_group(name: str) -> str:
        lowered = name.lower()
        if any(word in lowered for word in ("gpu", "nvidia", "geforce", "radeon", "graphics", "arc ")):
            return "gpu"
        if "battery" in lowered:
            return "battery"
        if any(word in lowered for word in ("ssd", "hdd", "drive", "nvme")):
            return "disk"
        return "chip"

    # ------------------------------------------------------------------- read
    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        if self._namespace is None:
            return values
        for row in _query(self._namespace, "Sensor"):
            nid = f"lhm:{row.get('Identifier')}"
            if nid not in self._nodes:
                continue
            value = row.get("Value")
            if value is None:
                continue
            try:
                values[nid] = float(value)
            except (TypeError, ValueError):
                continue
        return values
