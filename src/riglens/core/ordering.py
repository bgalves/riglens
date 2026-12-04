"""Ordering of the root hardware groups by component family.

RigLens groups side by side everything of the same kind. We reproduce that:
CPU first, then memory (board SPD modules, totals), disks, GPUs, battery, ACPI and
finally anything unrecognised.
"""

from __future__ import annotations

import re

from .dedupe import classify

CATEGORY_ORDER = ["cpu", "memory", "disk", "gpu", "battery", "acpi", "other"]

_SUBGROUP_HINTS = {
    "memory": ("timing", "capacities", "dimm"),
    "disk": ("smart", "capacities"),
}

_MEMORY_WORDS = ("memory", "memória", "dimm", "ddr", "spd", "g skill", "gskill",
                 "corsair", "kingston fury", "total memory", "virtual memory")
_DISK_WORDS = ("disco", "disk", "ssd", "nvme", "hdd", "drive", "toshiba", "kingston",
               "samsung", "wd ", "seagate", "crucial", "volume", "smart", "ata ", "scsi")
_BATTERY_WORDS = ("battery", "bateria", "ups")
_ACPI_WORDS = ("acpi", "thermal zone")


def category_of(node) -> str:
    """Family name for a hardware group node."""
    label = (node.label or "").lower()

    hardware = classify(node.label)
    if hardware is not None:
        return hardware[0]  # "cpu" | "gpu"

    if any(word in label for word in _ACPI_WORDS):
        return "acpi"
    if any(word in label for word in _BATTERY_WORDS):
        return "battery"
    if any(word in label for word in _DISK_WORDS):
        return "disk"
    if any(word in label for word in _MEMORY_WORDS):
        return "memory"

    children = {child.label.strip().lower() for child in node.children}
    for family, hints in _SUBGROUP_HINTS.items():
        if children & set(hints) and family in ("memory", "disk"):
            # "Capacities" alone is ambiguous; require a memory/disk-only marker.
            if family == "memory" and "timing" in children:
                return "memory"
            if family == "disk" and "smart" in label:
                return "disk"

    if re.search(r"\(#\d+\)$", label):  # SPD module names end with "(#n)"
        return "memory"
    return "other"


def sort_key(node) -> tuple[int, str]:
    family = category_of(node)
    try:
        rank = CATEGORY_ORDER.index(family)
    except ValueError:  # pragma: no cover - defensive
        rank = len(CATEGORY_ORDER)
    return rank, (node.label or "").lower()
