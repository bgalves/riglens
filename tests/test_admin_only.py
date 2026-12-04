"""Rows that need elevation must never show a made-up number."""

from riglens.config import Config
from riglens.core.registry import Registry
from riglens.core.sampler import StatsKeeper
from riglens.core.sensor import Node, SensorKind
from riglens.providers.base import HardwareProvider


class _AdminOnlyProvider(HardwareProvider):
    name = "fakelhm"

    def build(self):
        group = Node(nid="cpu", label="CPU", status="info")
        leaf = group.add(Node(nid="cpu.volts", label="Voltages", status="info"))
        leaf.add(Node(nid="v1", label="Core #1 VID", kind=SensorKind.VOLTAGE, unit="V",
                      admin_only=True, status="admin"))
        leaf.add(Node(nid="w1", label="Package", kind=SensorKind.POWER, unit="W",
                      admin_only=True, status="admin"))
        return [group]

    def read(self):
        return {"v1": 1.55, "w1": 0.0}


def test_admin_only_values_are_ignored_without_elevation(tmp_path, monkeypatch):
    monkeypatch.setattr("riglens.core.sampler.is_admin", lambda: False)
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [_AdminOnlyProvider(cfg)])
    registry.build()
    keeper = StatsKeeper(registry)

    keeper.apply(registry.read_all())

    for nid in ("v1", "w1"):
        node = registry.index[nid]
        assert node.value is None
        assert node.status == "admin"


def test_admin_only_values_fill_when_elevated(tmp_path, monkeypatch):
    monkeypatch.setattr("riglens.core.sampler.is_admin", lambda: True)
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [_AdminOnlyProvider(cfg)])
    registry.build()
    keeper = StatsKeeper(registry)

    keeper.apply(registry.read_all())

    assert registry.index["v1"].value == 1.55
    assert registry.index["w1"].value == 0.0
    assert registry.index["v1"].status == "ok"
