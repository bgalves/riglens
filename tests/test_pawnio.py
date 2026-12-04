import sys
import types

from riglens.core import pawnio


def test_driver_absent_when_paths_and_service_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(pawnio, "DRIVER_PATHS", [tmp_path / "nao_existe.sys"])

    def fake_run(*args, **kwargs):
        return types.SimpleNamespace(stdout="[SC] OpenService FALHOU 1060:")

    monkeypatch.setattr(pawnio.subprocess, "run", fake_run)
    assert pawnio.driver_present() is False


def test_driver_present_when_sys_file_exists(tmp_path, monkeypatch):
    fake_driver = tmp_path / "PawnIO.sys"
    fake_driver.write_bytes(b"MZ")
    monkeypatch.setattr(pawnio, "DRIVER_PATHS", [fake_driver])
    assert pawnio.driver_present() is True


def test_driver_present_when_service_reports_running(tmp_path, monkeypatch):
    monkeypatch.setattr(pawnio, "DRIVER_PATHS", [tmp_path / "nao_existe.sys"])
    monkeypatch.setattr(
        pawnio.subprocess,
        "run",
        lambda *a, **k: types.SimpleNamespace(stdout="STATE : 4  RUNNING"),
    )
    assert pawnio.driver_present() is True


def test_bundled_installer_exists():
    setup = pawnio.installer_path()
    assert setup.name == "PawnIO_setup.exe"
    if getattr(sys, "frozen", False):
        return  # no bundle de teste o caminho é o _MEIPASS
    assert setup.is_file(), "vendor/PawnIO/PawnIO_setup.exe tem de ir no pacote"
