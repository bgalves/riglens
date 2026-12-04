"""Text report writer (File ▸ Save Monitoring data).

Layout follows the format observed in the analysed target: a report title,
version line, a ``Binaries`` section and tab-separated sensor rows.
"""

from __future__ import annotations

import platform
import sys
from datetime import datetime

from .. import APP_NAME, __version__
from .sensor import Node, format_value

SEPARATOR = "\t"


def _row(label: str, value: str, minimum: str, maximum: str) -> str:
    return SEPARATOR.join([label, value, minimum, maximum])


def build_report(root: Node, temp_unit: int = 0, title: str = "RigLens Report") -> str:
    lines: list[str] = [
        title,
        f"{APP_NAME} version {__version__}",
        f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
        "",
        "Binaries",
        "--------",
        f"Python\t{platform.python_version()}",
        f"OS\t{platform.system()} {platform.release()} ({platform.version()})",
        f"Architecture\t{platform.machine()}",
        f"Executable\t{sys.executable}",
        "",
    ]

    for group in root.children:
        lines.append(group.label)
        lines.append("-" * len(group.label))
        _emit(group, lines, temp_unit, depth=1)
        lines.append("")

    return "\n".join(lines)


def _emit(node: Node, lines: list[str], temp_unit: int, depth: int) -> None:
    indent = "  " * depth
    for child in node.children:
        if child.children:
            lines.append(f"{indent}{child.label}")
            _emit(child, lines, temp_unit, depth + 1)
            continue
        value = format_value(child, temp_unit)
        minimum = _format_bound(child, child.minimum, temp_unit)
        maximum = _format_bound(child, child.maximum, temp_unit)
        lines.append(_row(f"{indent}{child.label}", value, minimum, maximum))


def _format_bound(node: Node, bound: float | None, temp_unit: int) -> str:
    if bound is None:
        return ""
    clone = Node(
        nid=node.nid,
        label=node.label,
        kind=node.kind,
        unit=node.unit,
        value=bound,
        decimals=node.decimals,
        status="ok",
    )
    return format_value(clone, temp_unit)


def save_report(path: str, root: Node, temp_unit: int = 0) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build_report(root, temp_unit))
