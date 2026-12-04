from riglens.config import Config
from riglens.core.diagnostics import build_report, missing_categories, present_categories
from riglens.core.registry import Registry
from riglens.providers.dummy import DummyProvider


def _registry(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [DummyProvider(cfg)])
    registry.build()
    return registry, cfg


def test_report_lists_every_provider(tmp_path):
    registry, cfg = _registry(tmp_path)
    text = build_report(registry, cfg)
    assert "Providers" in text and "[OK ] demo" in text
    assert "Total de sensores:" in text


def test_missing_categories_reported_for_cpu_only_tree(tmp_path):
    registry, cfg = _registry(tmp_path)
    # demo tree has Temperatures/Voltages/Fans, so nothing missing
    assert missing_categories(registry) == []
    assert {"Temperatures", "Voltages", "Fans"} <= present_categories(registry)

    text = build_report(registry, cfg)
    assert "Categorias de CPU: completas" in text


class _BrokenProvider:
    name = "broken"
    available = False
    reason = "sem driver"
    cache_ms = 0

    def probe(self):
        return False

    def build(self):
        return []

    def read(self):
        return {}

    def close(self):
        pass


def test_unavailable_provider_reason_is_shown(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [_BrokenProvider()])
    registry.build()
    text = build_report(registry, cfg)
    assert "[N/A] broken" in text
    assert "motivo: sem driver" in text


def test_hint_mentions_free_source(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [])
    registry.build()
    text = build_report(registry, cfg)
    assert "LibreHardwareMonitor" in text
    assert "PawnIO" in text
