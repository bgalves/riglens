"""Provider registry: builds the tree and aggregates readings."""

from __future__ import annotations

import time

from ..config import Config
from ..providers.base import HardwareProvider
from .dedupe import dedupe
from .ordering import sort_key as family_sort_key
from .sensor import GROUP_ORDER, Node


class Registry:
    """Owns every provider, the merged node tree and the value cache."""

    def __init__(self, cfg: Config, providers: list[HardwareProvider]) -> None:
        self.cfg = cfg
        self.providers = providers
        self.root = Node(nid="root", label="Computer", status="info")
        self.index: dict[str, Node] = {}
        self._last_poll: dict[str, float] = {}
        self.provider_nodes: dict[str, list[Node]] = {}

    # ------------------------------------------------------------------ build
    def build(self) -> Node:
        self.root = Node(nid="root", label="Computer", status="info")
        self.index = {}
        groups: list[tuple[str, Node]] = []

        for provider in self.providers:
            try:
                provider.available = provider.probe()
            except Exception:
                provider.available = False
            if not provider.available:
                continue
            try:
                built = provider.build()
                self.provider_nodes[provider.name] = built
                groups.extend((provider.name, group) for group in built)
            except Exception as exc:  # pragma: no cover - defensive
                provider.reason = f"erro ao construir: {exc}"

        for group in sorted(dedupe(groups), key=family_sort_key):
            self.root.add(group)
            for node in group.walk():
                self.index[node.nid] = node

        self._last_poll = {}
        return self.root

    # ------------------------------------------------------------------- read
    def read_all(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        now = time.monotonic()
        for provider in self.providers:
            if not provider.available:
                continue
            cache_ms = getattr(provider, "cache_ms", 0)
            last = self._last_poll.get(provider.name, 0.0)
            if cache_ms and (now - last) * 1000.0 < cache_ms:
                continue
            self._last_poll[provider.name] = now
            try:
                values.update(provider.read())
            except Exception:
                continue
        return values

    def apply_values(self, values: dict[str, float | None]) -> None:
        """Write a snapshot into the node tree (non-GUI/export path)."""
        for nid, value in values.items():
            node = self.index.get(nid)
            if node is None:
                continue
            node.value = value
            if value is not None and node.status in ("na", "admin"):
                node.status = "ok"

    def close(self) -> None:
        for provider in self.providers:
            try:
                provider.close()
            except Exception:
                pass

    # ------------------------------------------------------------------ stats
    def sensor_count(self) -> int:
        return sum(1 for node in self.index.values() if node.kind is not None and node.status != "info")
