"""Storage: physical disks (CIM), volumes (psutil) and SMART (smartctl).

Why physical disks *and* volumes: a machine can have more disks than letters
(unmounted, unlettered, dynamic volumes), and hardware monitors list one row per
**physical** disk. ``psutil.disk_partitions`` alone misses anything unmounted, so
the authoritative list comes from ``Win32_DiskDrive``; the volumes appear
separately underneath.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import psutil

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider


def _volumes_by_disk() -> dict[object, str]:
    """Map physical disk index -> "F:, G:" using CIM associations (read-only)."""
    ps = (
        "Get-CimInstance Win32_DiskDrive | ForEach-Object { "
        "$d = $_; $l = @(Get-CimAssociatedInstance -InputObject $d -ResultClassName Win32_DiskPartition | "
        "Get-CimAssociatedInstance -ResultClassName Win32_LogicalDisk | "
        "Select-Object -ExpandProperty DeviceID); "
        "[pscustomobject]@{ index = $d.Index; vols = ($l -join ',') } } | ConvertTo-Json -Compress"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=20, creationflags=0x08000000,
        ).stdout.strip()
        if not out:
            return {}
        data = json.loads(out)
        rows = data if isinstance(data, list) else [data]
        return {row.get("index"): (row.get("vols") or "") for row in rows}
    except Exception:  # pragma: no cover - host dependent
        return {}


def _counters() -> dict[object, dict[str, float]]:
    """Per physical disk performance counters (no admin needed)."""
    ps = (
        r"$c = Get-Counter '\PhysicalDisk(*)\% Disk Time',"
        r"'\PhysicalDisk(*)\Disk Read Bytes/sec','\PhysicalDisk(*)\Disk Write Bytes/sec' "
        "-ErrorAction SilentlyContinue; "
        "$c.CounterSamples | ForEach-Object { [pscustomobject]@{ "
        "path = $_.Path; value = $_.CookedValue } } | ConvertTo-Json -Compress"
    )
    out: dict[object, dict[str, float]] = {}
    try:
        raw = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True, text=True, timeout=20, creationflags=0x08000000,
        ).stdout.strip()
        if not raw:
            return {}
        data = json.loads(raw)
        rows = data if isinstance(data, list) else [data]
        for row in rows:
            path = str(row.get("path") or "")
            instance = path.split("physicaldisk(")[-1].split(")")[0]
            index = instance.strip().split(" ")[0]
            if not index.isdigit():
                continue
            bucket = out.setdefault(int(index), {})
            if "% disk time" in path:
                bucket["busy"] = float(row.get("value") or 0)
            elif "read bytes/sec" in path:
                bucket["read"] = float(row.get("value") or 0) / (1024**2)
            elif "write bytes/sec" in path:
                bucket["write"] = float(row.get("value") or 0) / (1024**2)
    except Exception:  # pragma: no cover - host dependent
        return {}
    return out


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


class DiskProvider(HardwareProvider):
    name = "disks"
    cache_ms = 5000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._smart_nodes: dict[str, Node] = {}

    # ---------------------------------------------------------------- smart
    @staticmethod
    def _smartctl() -> str | None:
        return shutil.which("smartctl")

    def _scan(self) -> list[str]:
        exe = self._smartctl()
        if not exe:
            return []
        try:
            out = subprocess.run(
                [exe, "--scan-open", "-j"],
                capture_output=True, text=True, timeout=15, creationflags=0x08000000,
            ).stdout
            return [d.get("name", "") for d in json.loads(out or "{}").get("devices", [])
                    if d.get("name")]
        except Exception:  # pragma: no cover - host dependent
            return []

    def _smart_json(self, device: str) -> dict:
        exe = self._smartctl()
        if not exe:
            return {}
        try:
            out = subprocess.run(
                [exe, "-a", "-j", device],
                capture_output=True, text=True, timeout=20, creationflags=0x08000000,
            ).stdout
            return json.loads(out or "{}")
        except Exception:  # pragma: no cover - host dependent
            return {}

    # ---------------------------------------------------------------- build
    def build(self) -> list[Node]:
        group = Node(nid="disks", label="Discos", status="info", icon_kind="disk")
        drives = _cim("Win32_DiskDrive")

        # Say the count out loud: identical models otherwise look like duplicates.
        group.add(
            Node(
                nid="disks.count",
                label=f"Discos físicos: {len(drives)}",
                kind=SensorKind.TEXT,
                status="info",
                icon_kind="disk",
            )
        )

        # 1) physical disks — authoritative count (3 disks = 3 rows, always)
        for row in drives:
            index = row.get("Index")
            model = (row.get("Model") or "Disco").strip()
            sub = group.add(
                Node(
                    nid=f"disk.index{index}",
                    label=("Disco #{idx}: {model} ({size:.0f} GB)").format(
                        idx=index, model=model,
                        size=float(row.get("Size") or 0) / (1024**3),
                    ),
                    status="info",
                    icon_kind="disk",
                )
            )
            size_gb = float(row.get("Size") or 0) / (1024**3)
            sub.add(
                Node(
                    nid=f"disk.index{index}.capacity",
                    label="Capacidade",
                    kind=SensorKind.CAPACITY,
                    unit="GB",
                    decimals=1,
                    value=size_gb,
                )
            )
            iface = (row.get("InterfaceType") or "").strip()
            temps = sub.add(Node(nid=f"disk.index{index}.temps", label="Temperatures",
                                 status="info", icon_kind="disk"))
            temps.add(Node(nid=f"disk.index{index}.temp", label="Temperatura",
                           kind=SensorKind.TEMPERATURE, unit="°C", decimals=1,
                           value=None, status="na",
                           note="nenhum sensor para este disco"))

            if iface:
                sub.add(Node(nid=f"disk.index{index}.iface",
                             label=f"Interface: {iface}", kind=SensorKind.TEXT, status="info"))
            media = (row.get("MediaType") or "").strip()
            if media:
                sub.add(Node(nid=f"disk.index{index}.media",
                             label=f"Tipo: {media}", kind=SensorKind.TEXT, status="info"))
            serial = (row.get("SerialNumber") or "").strip()
            if serial:
                sub.add(Node(nid=f"disk.index{index}.serial",
                             label=f"Serial: {serial}", kind=SensorKind.TEXT, status="info"))

        counters = _counters()
        for index, vols in _volumes_by_disk().items():
            node = next((c for c in group.children
                         if c.nid == f"disk.index{index}"), None)
            if node is None:
                continue
            if vols:
                node.add(Node(nid=f"disk.index{index}.vols", label=f"Volume: {vols}",
                              kind=SensorKind.TEXT, status="info"))

            metrics = counters.get(index, {})
            levels = node.add(Node(nid=f"disk.index{index}.levels", label="Levels",
                                   status="info", icon_kind="disk"))
            levels.add(Node(nid=f"disk.index{index}.levels.busy", label="Ocupação",
                            kind=SensorKind.LEVEL, unit="%", decimals=0,
                            value=metrics.get("busy")))

            util = node.add(Node(nid=f"disk.index{index}.util", label="Utilization",
                                 status="info", icon_kind="disk"))
            util.add(Node(nid=f"disk.index{index}.util.busy", label="% Disk Time",
                          kind=SensorKind.UTILIZATION, unit="%", decimals=0,
                          value=metrics.get("busy")))

            band = node.add(Node(nid=f"disk.index{index}.band", label="Bandwidth",
                                 status="info", icon_kind="disk"))
            band.add(Node(nid=f"disk.index{index}.band.read", label="Read Rate",
                          kind=SensorKind.BANDWIDTH, unit="MB/s", decimals=2,
                          value=metrics.get("read")))
            band.add(Node(nid=f"disk.index{index}.band.write", label="Write Rate",
                          kind=SensorKind.BANDWIDTH, unit="MB/s", decimals=2,
                          value=metrics.get("write")))

            caps = node.add(Node(nid=f"disk.index{index}.caps", label="Capacities",
                                 status="info", icon_kind="disk"))
            total_gb = float(next((r.get("Size") for r in drives
                                   if r.get("Index") == index), 0) or 0) / (1024**3)
            caps.add(Node(nid=f"disk.index{index}.caps.total", label="Total Space",
                          kind=SensorKind.CAPACITY, unit="GB", decimals=1, value=total_gb))
            free_gb = 0.0
            for letter in [v.strip() for v in vols.split(",") if v.strip()]:
                try:
                    free_gb += psutil.disk_usage(letter + "\\").free / (1024**3)
                except OSError:
                    continue
            caps.add(Node(nid=f"disk.index{index}.caps.free", label="Free Space",
                          kind=SensorKind.CAPACITY, unit="GB", decimals=1,
                          value=free_gb if vols else None))

        # 2) mounted volumes
        volumes = group.add(Node(nid="disks.volumes", label="Volumes", status="info",
                                 icon_kind="disk"))
        for idx, part in enumerate(psutil.disk_partitions(all=False)):
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except OSError:
                continue
            drive = part.device.rstrip("\\")
            vol = volumes.add(Node(nid=f"vol{idx}", label=f"{drive} ({part.fstype})",
                                   status="info", icon_kind="disk"))
            vol.add(Node(nid=f"vol{idx}.used", label="Utilização",
                         kind=SensorKind.UTILIZATION, unit="%", decimals=0,
                         value=usage.percent))
            vol.add(Node(nid=f"vol{idx}.free", label="Livre", kind=SensorKind.CAPACITY,
                         unit="GB", decimals=1, value=usage.free / (1024**3)))
            vol.add(Node(nid=f"vol{idx}.total", label="Total", kind=SensorKind.CAPACITY,
                         unit="GB", decimals=1, value=usage.total / (1024**3)))

        # 3) SMART (every disk that answers, identical models included)
        if self.cfg.use_smart:
            smart = group.add(Node(nid="disks.smart", label="SMART", status="info",
                                   icon_kind="disk"))
            for idx, device in enumerate(self._scan()):
                data = self._smart_json(device)
                model = (data.get("model_name") or device).strip()
                dev = smart.add(Node(nid=f"smart{idx}", label=f"{model} ({device})",
                                     status="info", icon_kind="disk"))
                temp = None
                try:
                    temp = float(data["temperature"]["current"])
                except Exception:
                    temp = None
                node = dev.add(
                    Node(nid=f"smart{idx}.temp", label="Temperatura",
                         kind=SensorKind.TEMPERATURE, unit="°C", value=temp,
                         status="ok" if temp is not None else "na",
                         note="" if temp is not None else "SMART requer admin / smartctl")
                )
                self._smart_nodes[node.nid] = node

                for attr in data.get("ata_smart_attributes", {}).get("table", []) or []:
                    name = attr.get("name") or f"Attr {attr.get('id')}"
                    raw = attr.get("raw", {}).get("value")
                    if raw is None or name.lower() == "temperature":
                        continue
                    dev.add(Node(nid=f"smart{idx}.{attr.get('id')}", label=name,
                                 kind=SensorKind.COUNTER, value=float(raw), decimals=0))

        if not group.children:
            group.add(Node(nid="disks.none", label="Sem discos acessíveis", status="na"))
        return [group]

    # ----------------------------------------------------------------- read
    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}

        counters = _counters()
        for index, vols in _volumes_by_disk().items():
            metrics = counters.get(index, {})
            values[f"disk.index{index}.levels.busy"] = metrics.get("busy")
            values[f"disk.index{index}.util.busy"] = metrics.get("busy")
            values[f"disk.index{index}.band.read"] = metrics.get("read")
            values[f"disk.index{index}.band.write"] = metrics.get("write")
            if vols:
                free_gb = 0.0
                for letter in [v.strip() for v in vols.split(",") if v.strip()]:
                    try:
                        free_gb += psutil.disk_usage(letter + "\\").free / (1024**3)
                    except OSError:
                        continue
                values[f"disk.index{index}.caps.free"] = free_gb
        for idx, part in enumerate(psutil.disk_partitions(all=False)):
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except OSError:
                continue
            values[f"vol{idx}.used"] = usage.percent
            values[f"vol{idx}.free"] = usage.free / (1024**3)
            values[f"vol{idx}.total"] = usage.total / (1024**3)

        exe = self._smartctl()
        if self.cfg.use_smart and exe:
            for idx, device in enumerate(self._scan()):
                data = self._smart_json(device)
                try:
                    values[f"smart{idx}.temp"] = float(data["temperature"]["current"])
                except Exception:
                    continue
        return values
