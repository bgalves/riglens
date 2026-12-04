"""Elevação: relançar o RigLens com privilégios de administrador via UAC.

Necessário apenas para leituras MSR/SMN/SMBus (temperaturas, tensões e ventoinhas
da CPU via LibreHardwareMonitor). Nada é instalado; é o UAC padrão do Windows.
"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path

SW_SHOWNORMAL = 1


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # pragma: no cover - non-Windows
        return False


def _target() -> tuple[str, str]:
    if getattr(sys, "frozen", False):
        return sys.executable, ""

    interpreter = Path(sys.executable)
    pythonw = interpreter.with_name("pythonw.exe")
    if pythonw.is_file():
        interpreter = pythonw
    launcher = Path(__file__).resolve().parents[3] / "run_riglens.pyw"
    return str(interpreter), f'"{launcher}"'


def relaunch_elevated() -> bool:
    """Spawn an elevated copy; caller should quit afterwards. False on refusal."""
    if is_admin():
        return False
    executable, params = _target()
    try:
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", executable, params, None, SW_SHOWNORMAL
        )
        return int(result) > 32
    except Exception:  # pragma: no cover - host dependent
        return False
