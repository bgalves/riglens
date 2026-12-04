# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — executável GUI sem consola (inclui vendor LHM + ícone próprio)."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

block_cipher = None
ROOT = Path(SPECPATH).resolve()

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "vendor" / "LibreHardwareMonitor"), "vendor/LibreHardwareMonitor"),
        (str(ROOT / "vendor" / "PawnIO"), "vendor/PawnIO"),
        (str(ROOT / "assets" / "riglens.ico"), "assets"),
    ],
    hiddenimports=collect_submodules("riglens") + ["pynvml"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="riglens",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # --noconsole: nenhuma janela de consola
    disable_windowed_traceback=True,  # falhas vão para o log, sem popup bloqueante
    icon=str(ROOT / "assets" / "riglens.ico"),
)
