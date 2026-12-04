"""HWiNFO shared-memory provider (no driver shipped by RigLens).

If the user runs HWiNFO with "Shared Memory Support" enabled, it publishes a
read-only memory-mapped section with every sensor it collected (CPU temps,
voltages, fans, power, clocks…). RigLens only parses that buffer; it does not
ship, load or call any driver.

Public layout (``HWiNFO_SENSORS_SHARED_MEM2``):

    DWORD  dwSignature        ('HWiS')
    DWORD  dwVersion
    DWORD  dwRevision
    int64  poll_time
    DWORD  offsetOfSensorSection
    DWORD  sizeOfSensorElement
    DWORD  numSensorElements
    DWORD  offsetOfReadingSection
    DWORD  sizeOfReadingElement
    DWORD  numReadingElements

Reading elements carry ``tReading`` (1 temp, 2 volt, 3 fan, 4 current, 5 power,
6 clock, 7 usage, 8 other), a sensor index, labels, unit and four doubles.
"""

from __future__ import annotations

import ctypes
import struct
from ctypes import wintypes

from ..core.sensor import Node, SensorKind
from .base import HardwareProvider

SECTION_NAME = "Global\\HWiNFO_SENS_SM2"
SIGNATURE = 0x53695748  # 'HWiS'

READING_TYPES: dict[int, tuple[SensorKind, str, int]] = {
    1: (SensorKind.TEMPERATURE, "Temperatures", 1),
    2: (SensorKind.VOLTAGE, "Voltages", 3),
    3: (SensorKind.FAN, "Fans", 0),
    4: (SensorKind.CURRENT, "Currents", 2),
    5: (SensorKind.POWER, "Powers", 2),
    6: (SensorKind.CLOCK, "Clocks", 0),
    7: (SensorKind.UTILIZATION, "Utilization", 0),
    8: (SensorKind.LEVEL, "Levels", 0),
}


HEADER_FORMAT = "<IIIqIIIIII"  # 44 bytes, no ctypes padding
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


def _header(buf: bytes) -> tuple[int, ...]:
    """Return (signature, version, revision, poll, off_sensor, size_sensor,
    num_sensor, off_reading, size_reading, num_reading)."""
    return struct.unpack_from(HEADER_FORMAT, buf, 0)


def _text(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("cp1252", "replace").strip()


def parse_shared_memory(buf: bytes) -> tuple[list[dict], list[dict]]:
    """Parse a raw copy of the shared section (pure function, unit-testable)."""
    if len(buf) < HEADER_SIZE:
        return [], []
    signature, _v, _r, _poll, off_sensor, size_sensor, num_sensor, off_reading, size_reading, num_reading = _header(buf)
    if signature != SIGNATURE:
        return [], []

    sensors: list[dict] = []
    for index in range(num_sensor):
        offset = off_sensor + index * size_sensor
        if offset + 8 + 256 > len(buf):
            break
        sensor_id, sensor_inst = struct.unpack_from("<II", buf, offset)
        name = _text(buf[offset + 8: offset + 136])
        sensors.append({"id": sensor_id, "inst": sensor_inst, "name": name})

    readings: list[dict] = []
    for index in range(num_reading):
        offset = off_reading + index * size_reading
        if offset + 308 > len(buf):
            break
        reading_type, sensor_index, reading_id = struct.unpack_from("<III", buf, offset)
        label = _text(buf[offset + 12: offset + 140])
        unit = _text(buf[offset + 268: offset + 284])
        value, minimum, maximum = struct.unpack_from("<ddd", buf, offset + 284)
        readings.append(
            {
                "type": reading_type,
                "sensor_index": sensor_index,
                "reading_id": reading_id,
                "label": label,
                "unit": unit,
                "value": value,
                "min": minimum,
                "max": maximum,
            }
        )
    return sensors, readings


class HwinfoProvider(HardwareProvider):
    name = "hwinfo"
    cache_ms = 2000

    def __init__(self, cfg) -> None:
        super().__init__(cfg)
        self._handle = None
        self._view = None
        self._nodes: dict[str, Node] = {}

    # ------------------------------------------------------------------ probe
    def probe(self) -> bool:
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.OpenFileMappingW.restype = wintypes.HANDLE
            handle = kernel32.OpenFileMappingW(0x0004, False, SECTION_NAME)  # FILE_MAP_READ
            if not handle:
                self.reason = "HWiNFO shared memory não encontrada (ative Shared Memory Support)"
                return False
            self._handle = handle
            return True
        except Exception:  # pragma: no cover - host dependent
            self.reason = "HWiNFO shared memory indisponível"
            return False

    def _read_buffer(self) -> bytes | None:
        if self._handle is None:
            return None
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.MapViewOfFile.restype = ctypes.c_void_p
            pointer = kernel32.MapViewOfFile(self._handle, 0x0004, 0, 0, 0)
            if not pointer:
                return None
            head = ctypes.string_at(pointer, HEADER_SIZE)
            _sig, _v, _r, _poll, _off_s, size_s, num_s, off_r, size_r, num_r = _header(head)
            size = off_r + size_r * max(num_r, 1)
            data = ctypes.string_at(pointer, min(size, 8 * 1024 * 1024))
            kernel32.UnmapViewOfFile(ctypes.c_void_p(pointer))
            return data
        except Exception:  # pragma: no cover - host dependent
            return None

    # ------------------------------------------------------------------ build
    def build(self) -> list[Node]:
        data = self._read_buffer()
        if not data:
            return []
        sensors, readings = parse_shared_memory(data)
        groups: dict[str, Node] = {}

        for reading in readings:
            mapping = READING_TYPES.get(reading["type"])
            if mapping is None:
                continue
            kind, group_label, decimals = mapping
            sensor = (
                sensors[reading["sensor_index"]]
                if 0 <= reading["sensor_index"] < len(sensors)
                else {"name": "HWiNFO"}
            )
            group = groups.get(sensor["name"])
            if group is None:
                group = Node(
                    nid=f"hwinfo:{sensor['name']}",
                    label=sensor["name"],
                    status="info",
                    icon_kind="chip",
                )
                groups[sensor["name"]] = group
            leaf = next((child for child in group.children if child.label == group_label), None)
            if leaf is None:
                leaf = group.add(Node(nid=f"hwinfo:{sensor['name']}:{group_label}",
                                      label=group_label, status="info"))
            node = leaf.add(
                Node(
                    nid=f"hwinfo:{sensor['name']}:{reading['label']}:{reading['reading_id']}",
                    label=reading["label"] or "Sensor",
                    kind=kind,
                    unit=reading["unit"] or {"Temperatures": "°C", "Voltages": "V",
                                             "Fans": "RPM", "Currents": "A", "Powers": "W",
                                             "Clocks": "MHz", "Utilization": "%",
                                             "Levels": "%"}.get(group_label, ""),
                    decimals=decimals,
                )
            )
            self._nodes[node.nid] = node
        return list(groups.values())

    # ------------------------------------------------------------------- read
    def read(self) -> dict[str, float | None]:
        data = self._read_buffer()
        if not data:
            return {}
        sensors, readings = parse_shared_memory(data)
        values: dict[str, float | None] = {}
        for reading in readings:
            sensor = (
                sensors[reading["sensor_index"]]
                if 0 <= reading["sensor_index"] < len(sensors)
                else {"name": "HWiNFO"}
            )
            nid = f"hwinfo:{sensor['name']}:{reading['label']}:{reading['reading_id']}"
            if nid in self._nodes:
                values[nid] = float(reading["value"])
        return values
