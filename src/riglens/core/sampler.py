"""Background sampling thread — the GUI thread never touches hardware."""

from __future__ import annotations

import logging

from PySide6.QtCore import QThread, Signal

from .registry import Registry
from .elevate import is_admin
from .stats import Stats


class Sampler(QThread):
    """Periodically reads every provider and emits the new snapshot."""

    snapshot = Signal(dict)  # nid -> value

    def __init__(self, registry: Registry, interval_ms: int = 1000, parent=None) -> None:
        super().__init__(parent)
        self._registry = registry
        self._interval_ms = max(200, int(interval_ms))
        self._running = True

    def set_interval(self, interval_ms: int) -> None:
        self._interval_ms = max(200, int(interval_ms))

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:  # pragma: no cover - timing dependent
        while self._running:
            try:
                values = self._registry.read_all()
            except Exception:  # nunca deixar o thread morrer em silêncio
                logging.exception("sampler: falha em read_all")
                values = {}
            if values:
                self.snapshot.emit(values)
            else:
                logging.info("sampler: ciclo sem valores")
            self.msleep(self._interval_ms)


class StatsKeeper:
    """Applies snapshots to the tree and keeps session min/max."""

    def __init__(self, registry: Registry) -> None:
        self.registry = registry
        self.stats = Stats()

    def apply(self, values: dict[str, float | None]) -> None:
        elevated = is_admin()
        for nid, value in values.items():
            node = self.registry.index.get(nid)
            if node is None:
                continue
            if node.admin_only and not elevated:
                # Driver is loaded but MSR/SMN reads are zeroed without admin:
                # showing 0.00 W / 1.550 V here would be a lie.
                node.value = None
                node.status = "admin"
                continue
            node.value = value
            if value is not None and node.status in ("na", "admin"):
                node.status = "ok"
            pair = self.stats.update(nid, value)
            node.minimum = pair.minimum
            node.maximum = pair.maximum

    def clear(self) -> None:
        self.stats.clear()
        for node in self.registry.index.values():
            node.minimum = None
            node.maximum = None
