"""Regression: every depth must be notified, or the view only repaints on hover."""

from PySide6.QtCore import QModelIndex  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from riglens.config import Config  # noqa: E402
from riglens.core.registry import Registry  # noqa: E402
from riglens.core.stats import Stats  # noqa: E402
from riglens.providers.dummy import DummyProvider  # noqa: E402
from riglens.ui.sensor_model import SensorModel  # noqa: E402


def _app():
    return QApplication.instance() or QApplication([])


def _model(tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    registry = Registry(cfg, [DummyProvider(cfg)])
    registry.build()
    return SensorModel(registry.root, Stats(), cfg.temp_unit)


def test_refresh_emits_once_per_parent_node(tmp_path):
    """Every node with children must emit its own range.

    Notifying only the top-level rows leaves leaf rows unpainted until hover —
    that was the "frozen values" bug.
    """
    _app()
    model = _model(tmp_path)

    expected = 0

    def count_parents(index):
        nonlocal expected
        rows = model.rowCount(index)
        if rows:
            expected += 1
            for row in range(rows):
                count_parents(model.index(row, 0, index))

    count_parents(QModelIndex())

    calls = []
    model.dataChanged.connect(lambda tl, br, roles=None: calls.append((tl.row(), br.row())))
    model.refresh_all()

    assert expected >= 3, "árvore de teste demasiado rasa para o teste valer"
    assert len(calls) == expected, (
        f"esperava {expected} notificações (uma por nó com filhos), veio {len(calls)}"
    )
