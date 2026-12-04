"""Provider interface: every hardware backend implements build() + read()."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..config import Config
from ..core.sensor import Node, SensorKind


class HardwareProvider(ABC):
    """Base class for a hardware monitoring backend."""

    name: str = "provider"
    requires_admin: bool = False

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.available: bool = False
        self.reason: str = ""

    # ------------------------------------------------------------------ api
    def probe(self) -> bool:
        """Cheap check used before build(); override in subclasses."""
        return True

    @abstractmethod
    def build(self) -> list[Node]:
        """Return the static node tree contributed by this provider."""

    @abstractmethod
    def read(self) -> dict[str, float | None]:
        """Return the current value for every sensor id built earlier."""

    def close(self) -> None:  # pragma: no cover - default no-op
        return None

    # --------------------------------------------------------------- helpers
    def sensor(
        self,
        nid: str,
        label: str,
        kind: SensorKind,
        unit: str | None = None,
        decimals: int = 1,
        status: str = "ok",
        note: str = "",
    ) -> Node:
        return Node(
            nid=nid,
            label=label,
            kind=kind,
            unit=unit,
            decimals=decimals,
            status=status,
            note=note,
        )

    def text(self, nid: str, label: str) -> Node:
        return Node(nid=nid, label=label, kind=SensorKind.TEXT, status="info")
