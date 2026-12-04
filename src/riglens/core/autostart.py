"""Arranque automático com o Windows (HKCU\\...\\Run).

Só usa o registo do utilizador — não requer admin, não escreve em HKLM e pode ser
removido a qualquer momento pelas Options.
"""

from __future__ import annotations

import sys
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "RigLens"


def command_for_current_build() -> str:
    """Comando que o Windows deve executar no login, com aspas corretas."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'

    interpreter = Path(sys.executable)
    pythonw = interpreter.with_name("pythonw.exe")
    if pythonw.is_file():
        interpreter = pythonw

    launcher = Path(__file__).resolve().parents[2].parent / "run_riglens.pyw"
    return f'"{interpreter}" "{launcher}"'


def _winreg():
    import winreg  # importado tarde: os testes podem substituir em sys.modules

    return winreg


def is_enabled() -> bool:
    try:
        winreg = _winreg()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, VALUE_NAME)
            return bool(value)
    except OSError:
        return False
    except Exception:  # pragma: no cover - host dependent
        return False


def set_enabled(enabled: bool) -> bool:
    """Liga/desliga o arranque automático; devolve True se ficou como pedido."""
    try:
        winreg = _winreg()
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command_for_current_build())
            else:
                try:
                    winreg.DeleteValue(key, VALUE_NAME)
                except FileNotFoundError:
                    pass
        return is_enabled() is enabled
    except Exception:  # pragma: no cover - host dependent
        return False
