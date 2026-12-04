import sys
import types

import pytest

from riglens.core import autostart


class _FakeKey:
    def __init__(self, store, exists=True):
        self.store = store
        self.exists = exists

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def fake_winreg(monkeypatch):
    store: dict[str, str] = {}
    module = types.SimpleNamespace(
        HKEY_CURRENT_USER=object(),
        KEY_SET_VALUE=1,
        KEY_QUERY_VALUE=2,
        REG_SZ=1,
    )

    def open_key(root, path, reserved=0, access=0):
        return _FakeKey(store)

    def set_value(key, name, reserved, kind, value):
        key.store[name] = value

    def query_value(key, name):
        if name not in key.store:
            raise OSError("not found")
        return key.store[name], 1

    def delete_value(key, name):
        if name not in key.store:
            raise FileNotFoundError(name)
        del key.store[name]

    module.OpenKey = open_key
    module.SetValueEx = set_value
    module.QueryValueEx = query_value
    module.DeleteValue = delete_value
    monkeypatch.setitem(sys.modules, "winreg", module)
    return store


def test_enable_and_disable_roundtrip(fake_winreg):
    assert autostart.set_enabled(True) is True
    assert autostart.is_enabled() is True
    assert autostart.VALUE_NAME in fake_winreg
    assert autostart.set_enabled(False) is True
    assert autostart.is_enabled() is False


def test_command_is_quoted_and_points_to_launcher():
    command = autostart.command_for_current_build()
    assert command.startswith('"')
    if not getattr(sys, "frozen", False):
        assert "run_riglens.pyw" in command


def test_disable_when_missing_is_not_an_error(fake_winreg):
    assert autostart.set_enabled(False) is True
