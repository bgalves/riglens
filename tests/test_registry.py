from riglens.config import Config
from riglens.core.registry import Registry
from riglens.providers.dummy import DummyProvider


def test_registry_builds_index(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    root = reg.build()
    assert root.children
    assert "demo.temp0" in reg.index
    assert reg.sensor_count() >= 9


def test_registry_reads_values(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    values = reg.read_all()
    assert values
    assert all(isinstance(v, float) for v in values.values())


def test_groups_are_ordered_like_target(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    root = reg.build()
    labels = [child.label for child in root.children[0].children]
    assert labels[0] == "Temperatures"
    assert labels[1] == "Voltages"
