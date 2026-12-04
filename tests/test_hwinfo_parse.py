import struct

import pytest

from riglens.providers.hwinfo import SIGNATURE, parse_shared_memory


def _pack_text(value: str, length: int) -> bytes:
    raw = value.encode("cp1252")
    return raw[: length - 1].ljust(length, b"\x00")


def _buffer(sensors, readings):
    header_size = 20 + 6 * 4  # '<IIIq' + six DWORDs
    sensor_size = 264
    reading_size = 308
    sensor_offset = header_size
    reading_offset = sensor_offset + sensor_size * len(sensors)

    buf = bytearray()
    buf += struct.pack("<IIIq", SIGNATURE, 2, 0, 0)
    buf += struct.pack("<I", sensor_offset)
    buf += struct.pack("<I", sensor_size)
    buf += struct.pack("<I", len(sensors))
    buf += struct.pack("<I", reading_offset)
    buf += struct.pack("<I", reading_size)
    buf += struct.pack("<I", len(readings))

    for sensor in sensors:
        buf += struct.pack("<II", sensor["id"], sensor["inst"])
        buf += _pack_text(sensor["name"], 128)
        buf += _pack_text(sensor["name"], 128)

    for reading in readings:
        buf += struct.pack("<III", reading["type"], reading["sensor_index"], reading["id"])
        buf += _pack_text(reading["label"], 128)
        buf += _pack_text(reading["label"], 128)
        buf += _pack_text(reading.get("unit", ""), 16)
        buf += struct.pack("<ddd", reading["value"], reading.get("min", 0.0), reading.get("max", 0.0))
    return bytes(buf)


def test_parse_header_and_readings():
    data = _buffer(
        [{"id": 1, "inst": 0, "name": "AMD Ryzen 7 3700X"}],
        [
            {"type": 1, "sensor_index": 0, "id": 11, "label": "CPU (Tctl/Tdie)", "unit": "°C", "value": 61.5},
            {"type": 2, "sensor_index": 0, "id": 12, "label": "CPU Core Voltage", "unit": "V", "value": 1.1},
        ],
    )
    sensors, readings = parse_shared_memory(data)
    assert sensors[0]["name"] == "AMD Ryzen 7 3700X"
    assert [r["label"] for r in readings] == ["CPU (Tctl/Tdie)", "CPU Core Voltage"]
    assert readings[0]["value"] == pytest.approx(61.5)
    assert readings[1]["unit"] == "V"


def test_bad_signature_is_ignored():
    data = bytearray(_buffer([{"id": 1, "inst": 0, "name": "X"}], []))
    data[0:4] = b"XXXX"
    assert parse_shared_memory(bytes(data)) == ([], [])


def test_short_buffer_is_ignored():
    assert parse_shared_memory(b"HWiS") == ([], [])
