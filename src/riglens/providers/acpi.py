"""ACPI thermal zones (root\\WMI MSAcpi_ThermalZoneTemperature)."""

from __future__ import annotations

import json
import subprocess

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


class AcpiProvider(HardwareProvider):
    name = "acpi"
    requires_admin = True
    cache_ms = 3000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._nodes: list[Node] = []
        self._group: Node | None = None
        self._available = False

    def probe(self) -> bool:
        rows = self._query()
        self._available = bool(rows)
        if not rows:
            self.reason = "sem zonas térmicas expostas (requer admin ou ACPI não suportado)"
        return self._available

    @staticmethod
    def _query() -> list[dict]:
        cmd = [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
            "| Select-Object InstanceName,CurrentTemperature | ConvertTo-Json -Depth 2",
        ]
        try:
            out = subprocess.run(
                cmd, capture_output=True, text=True, timeout=15, creationflags=0x08000000
            ).stdout.strip()
            if not out:
                return []
            data = json.loads(out)
            return data if isinstance(data, list) else [data]
        except Exception:  # pragma: no cover - host dependent
            return []

    def build(self) -> list[Node]:
        rows = self._query()
        group = Node(nid="acpi", label="ACPI", status="info", icon_kind="temperature")
        self._group = group
        for idx, row in enumerate(rows):
            name = (row.get("InstanceName") or f"Thermal Zone {idx}").split("\\")[-1]
            node = group.add(
                Node(
                    nid=f"acpi.zone{idx}.temp",
                    label=name,
                    kind=SensorKind.TEMPERATURE,
                    unit="°C",
                    decimals=1,
                    status="ok" if rows else "na",
                )
            )
            self._nodes.append(node)
        if not rows:
            group.add(
                Node(
                    nid="acpi.unavailable",
                    label="Zonas térmicas indisponíveis",
                    status="admin",
                    note="Execute como administrador para ler MSAcpi_ThermalZoneTemperature",
                )
            )
        return [group]

    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        rows = self._query()
        for node, row in zip(self._nodes, rows):
            raw = row.get("CurrentTemperature")
            if raw is None:
                continue
            # ACPI reports tenths of Kelvin
            values[node.nid] = float(raw) / 10.0 - 273.15
        return values
