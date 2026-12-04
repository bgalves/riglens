"""GPU provider: NVIDIA through NVML, generic names through CIM.

NVML comes from the ``nvidia-ml-py`` distribution (module name ``pynvml``); it
talks to the GPU driver's user-mode API, so no ring-0 access is needed here.
"""

from __future__ import annotations

import json
import subprocess

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


def _video_names() -> list[str]:
    cmd = [
        "powershell",
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        "Get-CimInstance Win32_VideoController | Select-Object Name | ConvertTo-Json",
    ]
    try:
        out = subprocess.run(
            cmd, capture_output=True, text=True, timeout=15, creationflags=0x08000000
        ).stdout.strip()
        data = json.loads(out or "[]")
        rows = data if isinstance(data, list) else [data]
        return [r.get("Name", "GPU") for r in rows]
    except Exception:  # pragma: no cover - host dependent
        return []


class GpuProvider(HardwareProvider):
    name = "gpu"
    cache_ms = 1000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._nvml = None
        self._handles: list = []
        self._maps: list[dict[str, Node]] = []

    def probe(self) -> bool:
        try:
            import pynvml  # noqa: F401

            pynvml.nvmlInit()
            self._nvml = pynvml
            return pynvml.nvmlDeviceGetCount() > 0
        except Exception:
            self.reason = "NVML indisponível (sem GPU NVIDIA)"
            return False

    def build(self) -> list[Node]:
        groups: list[Node] = []
        if self._nvml is not None:
            pynvml = self._nvml
            for idx in range(pynvml.nvmlDeviceGetCount()):
                handle = pynvml.nvmlDeviceGetHandleByIndex(idx)
                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode()
                group = Node(nid=f"gpu{idx}", label=name, status="info", icon_kind="gpu")
                mapping: dict[str, Node] = {}

                def add(key: str, label: str, kind: SensorKind, unit: str, dec: int) -> None:
                    node = group.add(
                        Node(
                            nid=f"gpu{idx}.{key}",
                            label=label,
                            kind=kind,
                            unit=unit,
                            decimals=dec,
                        )
                    )
                    mapping[key] = node

                add("temp", "Temperatura", SensorKind.TEMPERATURE, "°C", 1)
                add("util", "Utilização", SensorKind.UTILIZATION, "%", 0)
                add("clock", "Core clock", SensorKind.CLOCK, "MHz", 0)
                add("memclock", "Memória clock", SensorKind.CLOCK, "MHz", 0)
                add("fan", "Fan", SensorKind.FAN, "RPM", 0)
                add("power", "Power", SensorKind.POWER, "W", 2)
                add("mem_used", "VRAM usada", SensorKind.CAPACITY, "GB", 1)
                add("mem_total", "VRAM total", SensorKind.CAPACITY, "GB", 1)

                self._handles.append(handle)
                self._maps.append(mapping)
                groups.append(group)
            return groups

        # Fallback: adapter names only, so the tree still lists every GPU.
        group = Node(nid="gpu_fallback", label="GPU", status="info", icon_kind="gpu")
        for idx, name in enumerate(_video_names()):
            group.add(Node(nid=f"gpu_fallback{idx}", label=name, status="info"))
        if not group.children:
            group.add(Node(nid="gpu.none", label="Sem GPU detetada", status="na"))
        return [group]

    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        if self._nvml is None:
            return values
        pynvml = self._nvml
        for idx, (handle, mapping) in enumerate(zip(self._handles, self._maps)):
            try:
                values[f"gpu{idx}.temp"] = float(
                    pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                )
            except Exception:
                pass
            try:
                rates = pynvml.nvmlDeviceGetUtilizationRates(handle)
                values[f"gpu{idx}.util"] = float(rates.gpu)
            except Exception:
                pass
            try:
                values[f"gpu{idx}.clock"] = float(pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_GRAPHICS))
                values[f"gpu{idx}.memclock"] = float(pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_MEM))
            except Exception:
                pass
            try:
                values[f"gpu{idx}.fan"] = float(pynvml.nvmlDeviceGetFanSpeed(handle))
            except Exception:
                pass
            try:
                values[f"gpu{idx}.power"] = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
            except Exception:
                pass
            try:
                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                values[f"gpu{idx}.mem_used"] = mem.used / (1024**3)
                values[f"gpu{idx}.mem_total"] = mem.total / (1024**3)
            except Exception:
                pass
        return values

    def close(self) -> None:  # pragma: no cover - host dependent
        if self._nvml is not None:
            try:
                self._nvml.nvmlShutdown()
            except Exception:
                pass
