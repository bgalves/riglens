from riglens.config import Config
from riglens.core.export import build_report
from riglens.core.registry import Registry
from riglens.providers.dummy import DummyProvider


def _registry(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    return reg


def test_report_contains_sections(tmp_path):
    reg = _registry(tmp_path)
    report = build_report(reg.root)
    assert report.startswith("RigLens Report")
    assert "Binaries" in report
    assert "Temperatures" in report
    assert "Voltages" in report


def test_report_rows_are_tab_separated(tmp_path):
    reg = _registry(tmp_path)
    reg.read_all()
    report = build_report(reg.root)
    rows = [line for line in report.splitlines() if line.startswith("  ") and "\t" in line]
    assert rows, "expected sensor rows"
    for row in rows:
        assert row.count("\t") == 3
