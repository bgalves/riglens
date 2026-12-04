"""GUI smoke test: the window must build, populate and render offscreen."""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from riglens.config import Config  # noqa: E402
from riglens.core.registry import Registry  # noqa: E402
from riglens.providers.dummy import DummyProvider  # noqa: E402
from riglens.ui.main_window import MainWindow  # noqa: E402
from riglens.ui.sensor_model import COLUMNS  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_window_builds_with_menus(app, tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    window = MainWindow(cfg, reg)

    titles = [action.text().replace("&", "") for action in window.menuBar().actions()]
    assert titles == ["File", "View", "Tools", "Help"]

    model = window.model
    assert model.columnCount() == len(COLUMNS)
    assert model.rowCount() > 0
    window.close()


def test_snapshot_updates_model(app, tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    window = MainWindow(cfg, reg)

    window._on_snapshot({"demo.temp0": 42.0})
    node = reg.index["demo.temp0"]
    assert node.value == 42.0

    window.clear_min_max()
    assert window.keeper.stats.get("demo.temp0").minimum is None
    window.close()


def test_render_screenshot(app, tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    window = MainWindow(cfg, reg)
    window.resize(800, 500)
    pixmap = window.grab()
    target = tmp_path / "shot.png"
    assert pixmap.save(str(target))
    assert target.stat().st_size > 1000
    window.close()


def test_tray_and_quit_path(app, tmp_path):
    cfg = Config(tmp_path / "riglens.ini")
    reg = Registry(cfg, [DummyProvider(cfg)])
    reg.build()
    window = MainWindow(cfg, reg)

    assert hasattr(window, "tray")
    assert isinstance(window.tray.available, bool)

    window.quit_app()
    assert window._force_quit is True
