"""Generate our own .ico (no third-party artwork) from the code-drawn icon."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QBuffer, QByteArray, QIODevice  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402

from riglens.ui.icons import app_icon  # noqa: E402

SIZES = (16, 24, 32, 48, 64, 128, 256)


def png_bytes(size: int) -> bytes:
    pixmap = app_icon().pixmap(size, size)
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    pixmap.save(buffer, "PNG")
    buffer.close()
    return bytes(data)


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication([])
    images = [(size, png_bytes(size)) for size in SIZES]

    header = struct.pack("<HHH", 0, 1, len(images))
    directory = b""
    payload = b""
    offset = 6 + 16 * len(images)

    for size, blob in images:
        width = 0 if size >= 256 else size
        directory += struct.pack("<BBBBHHII", width, width, 0, 0, 1, 32, len(blob), offset)
        payload += blob
        offset += len(blob)

    target = ROOT / "assets" / "riglens.ico"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(header + directory + payload)
    print("ico:", target, target.stat().st_size, "bytes")
    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
