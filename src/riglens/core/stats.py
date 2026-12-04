"""Per-session min/max tracking (View ▸ Clear Min/Max)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Pair:
    minimum: float | None = None
    maximum: float | None = None


class Stats:
    """Accumulates minimum and maximum for every sensor id."""

    def __init__(self) -> None:
        self._data: dict[str, Pair] = {}

    def update(self, key: str, value: float | None) -> Pair:
        pair = self._data.setdefault(key, Pair())
        if value is None:
            return pair
        if pair.minimum is None or value < pair.minimum:
            pair.minimum = value
        if pair.maximum is None or value > pair.maximum:
            pair.maximum = value
        return pair

    def get(self, key: str) -> Pair:
        return self._data.get(key, Pair())

    def clear(self) -> None:
        self._data.clear()

    def __len__(self) -> int:  # pragma: no cover - trivial
        return len(self._data)
