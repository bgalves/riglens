"""CPU provider: identity/clock from CIM, per-core usage from psutil."""

from __future__ import annotations

import json
import subprocess

import psutil

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


def _cim(queries: str) -> list[dict]:
    """Run a PowerShell CIM query and return parsed JSON rows."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        f"Get-CimInstance {queries} | Select-Object * | ConvertTo-Json -Depth 3",
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=20, creationflags=0x08000000
        ).stdout.strip()
        if not out:
            return []
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except Exception:  # pragma: no cover - depends on host
        return []


class CpuProvider(HardwareProvider):
    name = "cpu"
    cache_ms = 1000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._rows: list[dict] = []
        self._group: Node | None = None
        self._cores: list[Node] = []
        self._clock: Node | None = None

    # ------------------------------------------------------------------ build
    def build(self) -> list[Node]:
        self._rows = _cim("Win32_Processor")
        total_cores = sum(int(r.get("NumberOfLogicalProcessors") or 1) for r in self._rows) or 1
        groups: list[Node] = []

        for idx, row in enumerate(self._rows or [{"Name": "CPU"}]):
            name = (row.get("Name") or "CPU").strip()
            group = Node(nid=f"cpu{idx}", label=name, status="info", icon_kind="chip")
            group.add(
                Node(
                    nid=f"cpu{idx}.package.util",
                    label="Utilização total",
                    kind=SensorKind.UTILIZATION,
                    unit="%",
                    decimals=0,
                )
            )
            self._clock = group.add(
                Node(
                    nid=f"cpu{idx}.package.clock",
                    label="Clock",
                    kind=SensorKind.CLOCK,
                    unit="MHz",
                    decimals=0,
                )
            )
            cores_group = group.add(Node(nid=f"cpu{idx}.cores", label="Cores", status="info", icon_kind="chip"))
            self._cores = []
            for core in range(total_cores if len(self._rows) == 1 else int(row.get("NumberOfLogicalProcessors") or 1)):
                node = cores_group.add(
                    Node(
                        nid=f"cpu{idx}.core{core}.util",
                        label=f"Core #{core}",
                        kind=SensorKind.UTILIZATION,
                        unit="%",
                        decimals=0,
                    )
                )
                self._cores.append(node)
            groups.append(group)

        self._group = groups[0] if groups else None
        psutil.cpu_percent(percpu=True)  # prime the counters
        return groups

    # ------------------------------------------------------------------- read
    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        try:
            per_core = psutil.cpu_percent(percpu=True)
            values[f"{self._group.nid if self._group else 'cpu0'}.package.util"] = sum(per_core) / max(
                len(per_core), 1
            )
            for node, usage in zip(self._cores, per_core):
                values[node.nid] = usage
            freq = psutil.cpu_freq()
            if freq and freq.current:
                values[f"{self._group.nid if self._group else 'cpu0'}.package.clock"] = float(
                    freq.current
                )
        except Exception:  # pragma: no cover - defensive
            pass
        return values
