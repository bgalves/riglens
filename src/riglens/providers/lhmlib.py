"""Direct bridge to LibreHardwareMonitorLib.dll (MPL-2.0), via a persistent
PowerShell worker.

Why this exists: CPU temperature (Tctl/Tdie), Vcore and fan RPM live behind
MSR/SMN/SMBus accesses that only a kernel driver can perform. LibreHardwareMonitor
is free and open source and already ships a Microsoft-signed driver (PawnIO), so
RigLens loads *its* library and reads its sensor tree — no driver of our own, no
signing certificate, no cost. Nothing is copied from LHM: it is consumed as a
library through its public API.

Why a worker: creating a `Computer` and `Add-Type`-ing the DLL costs ~1 s. Doing
that on every tick made the UI feel stuck. The worker opens the DLL once and then
answers one JSON line per sample (~50–200 ms).
"""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

from ..core import pawnio
from ..core.elevate import is_admin
from ..core.sensor import Node, SensorKind
from .base import HardwareProvider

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


def _vendor_dir() -> Path:
    """Where LibreHardwareMonitorLib.dll lives (dev tree or PyInstaller bundle)."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return base / "vendor" / "LibreHardwareMonitor"
    return Path(__file__).resolve().parents[3] / "vendor" / "LibreHardwareMonitor"


_VENDOR = _vendor_dir()

CANDIDATES = [
    str(_VENDOR / "LibreHardwareMonitorLib.dll"),
    r"C:\Program Files\LibreHardwareMonitor\LibreHardwareMonitorLib.dll",
    r"C:\Program Files (x86)\LibreHardwareMonitor\LibreHardwareMonitorLib.dll",
    r"C:\Tools\LibreHardwareMonitor\LibreHardwareMonitorLib.dll",
]

WORKER = r"""
$ErrorActionPreference = 'Stop'
$dll = '__DLL__'
Set-Location (Split-Path $dll)
Add-Type -Path $dll
$computer = New-Object LibreHardwareMonitor.Hardware.Computer
$computer.IsCpuEnabled = $true
$computer.IsGpuEnabled = $true
$computer.IsMemoryEnabled = $true
$computer.IsMotherboardEnabled = $true
$computer.IsStorageEnabled = $true
$computer.IsBatteryEnabled = $true
$computer.Open()
while ($true) {
    $line = [Console]::In.ReadLine()
    if ($null -eq $line) { break }
    if ($line -eq 'q') { break }
    $out = New-Object System.Collections.ArrayList
    foreach ($h in $computer.Hardware) {
        $h.Update()
        $vols = @()
        foreach ($sub in $h.SubHardware) { $vols += $sub.Name }
        $volTxt = ($vols -join ',')
        foreach ($s in $h.Sensors) {
            [void]$out.Add([pscustomobject]@{hw=$h.Name; hwid=$h.Identifier.ToString();
                vols=$volTxt; name=$s.Name;
                stype=$s.SensorType.ToString(); value=$s.Value})
        }
        foreach ($sub in $h.SubHardware) {
            $sub.Update()
            foreach ($s in $sub.Sensors) {
                [void]$out.Add([pscustomobject]@{hw=$h.Name; hwid=$h.Identifier.ToString();
                    vols=$volTxt; name=$s.Name;
                    stype=$s.SensorType.ToString(); value=$s.Value})
            }
        }
    }
    [Console]::Out.WriteLine((ConvertTo-Json -InputObject $out -Depth 3 -Compress))
    [Console]::Out.Flush()
}
$computer.Close()
"""


def _icon_for(name: str) -> str:
    lowered = name.lower()
    if any(word in lowered for word in ("nvidia", "geforce", "radeon", "gpu", "graphics")):
        return "gpu"
    if "battery" in lowered:
        return "battery"
    if any(word in lowered for word in ("ssd", "hdd", "nvme", "drive")):
        return "disk"
    return "chip"


def rows_to_tree(rows: list[dict], elevated: bool | None = None) -> tuple[list[Node], dict[str, Node]]:
    """Pure mapping from LHM sensor rows to RigLens nodes (unit-testable)."""
    groups: dict[str, Node] = {}
    nodes: dict[str, Node] = {}
    if elevated is None:
        elevated = is_admin()

    # Two identical disks share the model name; LHM's identifier + volume
    # letters are what tell them apart, so the group key is the identifier.
    labels: dict[str, str] = {}
    for row in rows:
        hw_id = str(row.get("hwid") or row.get("hw") or "Hardware")
        if hw_id in labels:
            continue
        base = str(row.get("hw") or "Hardware").strip()
        vols = [v.strip() for v in str(row.get("vols") or "").split(",") if v.strip()]
        labels[hw_id] = f"{base} ({', '.join(vols)})" if vols else base

    for row in rows:
        mapping = TYPE_MAP.get(str(row.get("stype") or ""))
        if mapping is None or row.get("value") is None:
            continue
        kind, group_label, unit, decimals = mapping
        key = str(row.get("hwid") or row.get("hw") or "Hardware")
        base = str(row.get("hw") or "Hardware")
        label = labels.get(key, base)
        group_label = group_label

        group = groups.get(key)
        if group is None:
            group = Node(nid=f"lhmlib:{key}", label=label, status="info", icon_kind=_icon_for(base))
            groups[key] = group

        leaf = next((child for child in group.children if child.label == group_label), None)
        if leaf is None:
            leaf = group.add(Node(nid=f"lhmlib:{key}:{group_label}", label=group_label, status="info"))

        needs_admin = kind in (SensorKind.TEMPERATURE, SensorKind.VOLTAGE, SensorKind.POWER,
                               SensorKind.FAN, SensorKind.FAN_PWM) and not elevated
        node = leaf.add(
            Node(
                nid=f"lhmlib:{key}:{group_label}:{row.get('name')}",
                label=str(row.get("name") or "Sensor"),
                kind=kind,
                unit=unit,
                decimals=decimals,
                status="admin" if needs_admin else "ok",
                note="requer administrador (MSR/SMN/SMBus)" if needs_admin else "",
                admin_only=needs_admin,
            )
        )
        nodes[node.nid] = node
    return list(groups.values()), nodes


class LhmLibProvider(HardwareProvider):
    name = "lhmlib"
    cache_ms = 0  # worker is cheap; sample every tick

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._dll: str | None = None
        self._nodes: dict[str, Node] = {}
        self._proc: subprocess.Popen | None = None
        self._lines: queue.Queue[str] = queue.Queue()
        self._reader: threading.Thread | None = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ probe
    def _find_dll(self) -> str | None:
        configured = self.cfg.get_str("LHM_DLL").strip()
        candidates = ([configured] if configured else []) + CANDIDATES
        for candidate in candidates:
            if candidate and Path(candidate).is_file():
                return candidate
        return None

    def probe(self) -> bool:
        self._dll = self._find_dll()
        if self._dll is None:
            self.reason = (
                "LibreHardwareMonitor não encontrado — instale (grátis) para CPU temp/volts/fans"
            )
            return False
        if not pawnio.driver_present():
            self.reason = (
                "driver PawnIO ausente — sem ele o LHM devolve zeros mesmo elevado. "
                "Use Tools ▸ Instalar driver PawnIO (grátis, assinado)"
            )
            return False
        if not self._query():
            self.reason = (
                "DLL encontrada, mas sem sensores: execute "
                "vendor\\LibreHardwareMonitor\\LibreHardwareMonitor.exe como administrador "
                "uma vez (instala o driver assinado PawnIO)"
            )
            return False
        return True

    # -------------------------------------------------------------- worker io
    def _start(self) -> bool:
        if self._dll is None:
            return False
        try:
            self._proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 WORKER.replace("__DLL__", self._dll)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
                cwd=os.path.dirname(self._dll),
                creationflags=0x08000000,  # CREATE_NO_WINDOW
            )
        except Exception:  # pragma: no cover - host dependent
            self._proc = None
            return False

        self._lines = queue.Queue()

        def pump() -> None:
            assert self._proc is not None and self._proc.stdout is not None
            for line in self._proc.stdout:
                line = line.strip()
                if line:
                    self._lines.put(line)

        self._reader = threading.Thread(target=pump, name="lhm-worker-reader", daemon=True)
        self._reader.start()
        return True

    def _stop(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if proc.stdin is not None:
                proc.stdin.write("q\n")
                proc.stdin.flush()
        except Exception:
            pass
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:  # pragma: no cover - host dependent
            pass

    def _query(self, timeout: float = 15.0) -> list[dict]:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                self._stop()
                if not self._start():
                    return []
            try:
                assert self._proc is not None and self._proc.stdin is not None
                self._proc.stdin.write(".\n")  # any token != 'q' means "sample now"
                self._proc.stdin.flush()
                line = self._lines.get(timeout=timeout)
            except queue.Empty:
                self._stop()
                return []
            except Exception:  # pragma: no cover - host dependent
                self._stop()
                return []

        try:
            data = json.loads(line)
            return data if isinstance(data, list) else [data]
        except Exception:  # pragma: no cover - host dependent
            return []

    # ------------------------------------------------------------------ build
    def build(self) -> list[Node]:
        groups, self._nodes = rows_to_tree(self._query())
        if not groups:
            self.reason = "LHM não devolveu sensores"
        return groups

    # ------------------------------------------------------------------- read
    def read(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        for row in self._query():
            mapping = TYPE_MAP.get(str(row.get("stype") or ""))
            if mapping is None or row.get("value") is None:
                continue
            _, group_label, _, _ = mapping
            key = str(row.get("hwid") or row.get("hw") or "Hardware")
            nid = f"lhmlib:{key}:{group_label}:{row.get('name')}"
            if nid in self._nodes:
                try:
                    values[nid] = float(row["value"])
                except (TypeError, ValueError):
                    continue
        return values

    def close(self) -> None:
        self._stop()
