"""Motherboard, BIOS and physical memory modules (WMI Win32_*)."""

from __future__ import annotations

import json
import subprocess

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


def _cim(cls: str) -> list[dict]:
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        f"Get-CimInstance {cls} | Select-Object * | ConvertTo-Json -Depth 2",
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=20, creationflags=0x08000000
        ).stdout.strip()
        if not out:
            return []
        data = json.loads(out)
        return data if isinstance(data, list) else [data]
    except Exception:  # pragma: no cover - host dependent
        return []


class MemoryProvider(HardwareProvider):
    name = "memory"
    cache_ms = 0  # static data only

    def build(self) -> list[Node]:
        baseboard = _cim("Win32_BaseBoard")
        modules = _cim("Win32_PhysicalMemory")

        group = Node(nid="mem", label="Memory", status="info", icon_kind="chip")
        if baseboard:
            board = baseboard[0]
            group.label = f"Memory ({board.get('Manufacturer', '')} {board.get('Product', '')})".strip()

        for idx, mod in enumerate(modules):
            slot = (mod.get("DeviceLocator") or mod.get("BankLabel") or f"Slot {idx}").strip()
            label = f"{slot}: {mod.get('Manufacturer', '')} {mod.get('PartNumber', '')}".strip()
            sub = group.add(Node(nid=f"mem.mod{idx}", label=label, status="info", icon_kind="chip"))
            size_gb = float(mod.get("Capacity") or 0) / (1024**3)
            sub.add(
                Node(
                    nid=f"mem.mod{idx}.capacity",
                    label="Capacidade",
                    kind=SensorKind.CAPACITY,
                    unit="GB",
                    value=size_gb,
                )
            )
            speed = mod.get("ConfiguredClockSpeed") or mod.get("Speed")
            if speed:
                sub.add(
                    Node(
                        nid=f"mem.mod{idx}.speed",
                        label="Velocidade",
                        kind=SensorKind.CLOCK,
                        unit="MHz",
                        value=float(speed),
                        decimals=0,
                    )
                )
        if not modules:
            group.add(Node(nid="mem.none", label="Sem módulos detetados", status="na"))
        return [group]

    def read(self) -> dict[str, float | None]:
        return {}
