"""PawnIO — driver kernel assinado que o LibreHardwareMonitor usa para MSR/SMN.

O RigLens **não** escreve driver próprio: apenas verifica se o PawnIO está
instalado e, se o utilizador pedir, executa o instalador oficial (assinado por
namazso.eu) que vai incluído em `vendor/PawnIO/`. Sem este driver, o LHM devolve
zeros/constantes para temperaturas, tensões e potências de CPU — mesmo elevado.
"""

from __future__ import annotations

import ctypes
import subprocess
import sys
from pathlib import Path

INSTALLER_NAME = "PawnIO_setup.exe"
DOC_URL = "https://pawnio.eu/"
DRIVER_PATHS = [
    Path(r"C:\Windows\System32\drivers\PawnIO.sys"),
    Path(r"C:\Program Files\PawnIO\PawnIO.sys"),
]


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[3]


def installer_path() -> Path:
    return _base_dir() / "vendor" / "PawnIO" / INSTALLER_NAME


def driver_present() -> bool:
    if any(path.is_file() for path in DRIVER_PATHS):
        return True
    try:
        out = subprocess.run(
            ["sc", "query", "PawnIO"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=0x08000000,
        ).stdout
        return "RUNNING" in out.upper() or "STOPPED" in out.upper()
    except Exception:  # pragma: no cover - host dependent
        return False


def install_silent() -> bool:
    """Run the bundled official installer elevated (-install -silent)."""
    setup = installer_path()
    if not setup.is_file():
        return False
    try:
        result = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", str(setup), "-install -silent", str(setup.parent), 1
        )
        return int(result) > 32
    except Exception:  # pragma: no cover - host dependent
        return False
