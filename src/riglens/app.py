"""Application entry point (GUI)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from . import APP_NAME, __version__
from .config import Config
from .core import i18n
from .core.registry import Registry
from .providers.acpi import AcpiProvider
from .providers.battery import BatteryProvider
from .providers.base import HardwareProvider
from .providers.cpu import CpuProvider
from .providers.disks import DiskProvider
from .providers.dummy import DummyProvider
from .providers.gpu import GpuProvider
from .providers.hwinfo import HwinfoProvider
from .providers.lhm import LhmProvider
from .providers.lhmlib import LhmLibProvider
from .providers.memory import MemoryProvider
from .ui.main_window import MainWindow  # import estático: garante o bundle


def _log_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    path = Path(base) / "riglens"
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_standard_streams() -> None:
    """A windowed (pythonw/.exe) process has stdout/stderr = None.

    Anything that prints would raise and PyInstaller would pop a blocking error
    dialog. Give the streams a valid sink so logging/printing never crashes.
    """
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(_log_dir() / "riglens.log", encoding="utf-8")],
    )


def build_providers(cfg: Config, demo: bool = False) -> list[HardwareProvider]:
    if demo:
        return [DummyProvider(cfg)]
    providers: list[HardwareProvider] = [CpuProvider(cfg), MemoryProvider(cfg), DiskProvider(cfg)]
    # User-installed monitors (own signed drivers): richest source of CPU temp/volt/fans.
    if cfg.use_lhm:
        providers.append(LhmProvider(cfg))
    if cfg.use_hwinfo:
        providers.append(HwinfoProvider(cfg))
    if cfg.use_lhmlib:
        providers.append(LhmLibProvider(cfg))
    if cfg.use_display:
        providers.append(GpuProvider(cfg))
    if cfg.use_acpi:
        providers.append(AcpiProvider(cfg))
    providers.append(BatteryProvider(cfg))
    return providers


SINGLE_INSTANCE = "riglens-single-instance"


def _server_name() -> str:
    """Separate the elevated instance: a user-mode instance must not swallow it."""
    return SINGLE_INSTANCE + ("-admin" if _elevated() else "")


def _elevated() -> bool:
    from .core.elevate import is_admin

    return is_admin()


def _notify_existing_instance() -> bool:
    """True if another RigLens is already running (asks it to show up)."""
    socket = QLocalSocket()
    socket.connectToServer(_server_name())
    if socket.waitForConnected(300):
        socket.write(b"show")
        socket.flush()
        socket.waitForBytesWritten(300)
        socket.disconnectFromServer()
        return True
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="riglens", description="RigLens graphical hardware monitor")
    parser.add_argument("--demo", action="store_true", help="usar sensores sintéticos")
    parser.add_argument("--smoke", action="store_true", help="arrancar, validar e sair")
    parser.add_argument("--screenshot", metavar="PATH", help="guardar PNG da janela e sair")
    parser.add_argument("--interval", type=int, default=0, help="intervalo de amostragem em ms")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--doctor", action="store_true", help="diagnóstico de providers e sair")
    parser.add_argument("--dump-cpu", action="store_true", help="dev: valores de CPU para o log e sair")
    parser.add_argument("--dump-ram", action="store_true", help="dev: valores de memória/SPD para o log e sair")
    parser.add_argument("--focus", metavar="TEXTO", help="dev: rolar a árvore até este rótulo antes da captura")
    parser.add_argument("--verify-live", action="store_true",
                        help="dev: confirma que a UI se repinta sozinha (sem rato)")
    args = parser.parse_args(argv)

    ensure_standard_streams()
    setup_logging()

    cfg = Config()
    i18n.configure(cfg.language)
    if args.interval:
        cfg.set("INTERVAL_MS", max(200, args.interval))

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("riglens")

    registry = Registry(cfg, build_providers(cfg, demo=args.demo))
    registry.build()

    if args.dump_cpu:
        from .core.sensor import SensorKind

        registry.read_all()
        registry.apply_values(registry.read_all())
        wanted = {SensorKind.TEMPERATURE, SensorKind.VOLTAGE, SensorKind.POWER,
                  SensorKind.FAN, SensorKind.FAN_PWM, SensorKind.CLOCK}
        for node in registry.root.walk():
            if node.kind in wanted:
                logging.info("CPU %-28s = %s %s (%s)", node.label, node.value, node.unit or "", node.status)
        registry.close()
        return 0

    if args.dump_ram:
        from .providers.lhmlib import LhmLibProvider as _L

        provider = next((p for p in registry.providers if isinstance(p, _L)), None)
        rows = provider._query() if provider else []
        from collections import Counter

        counts = Counter(str(row.get("hw") or "") for row in rows)
        for hw, count in counts.items():
            stypes = sorted({str(r.get("stype")) for r in rows if str(r.get("hw") or "") == hw})
            logging.info("HW %-34s | %2d sensores | %s", hw[:34], count, ",".join(stypes))
        for row in rows:
            hw = str(row.get("hw") or "")
            name = str(row.get("name") or "")
            if "DIMM" in name.upper() or "ram" in hw.lower() or "memory" in hw.lower():
                logging.info("RAM %-22s | %-24s | %-11s | %s",
                             hw[:22], name[:24], row.get("stype"), row.get("value"))
        registry.close()
        return 0

    if args.doctor:
        from .core.diagnostics import build_report

        report = build_report(registry, cfg)
        logging.info(report)
        print(report, flush=True)
        registry.close()
        return 0

    # Imported lazily so --help/--version work without a display.
    from .ui.main_window import MainWindow

    one_shot = bool(args.screenshot or args.smoke or args.doctor)
    if not one_shot and not _elevated() and _notify_existing_instance():
        logging.info("instância já em execução — a reabrir a janela existente")
        return 0

    window = MainWindow(cfg, registry, interactive=not one_shot, start_sampler=not args.smoke)
    server = None
    if not one_shot:
        QLocalServer.removeServer(_server_name())
        server = QLocalServer()
        server.listen(_server_name())
        server.newConnection.connect(window.tray.show_window)
    window.show()

    if args.verify_live:
        def pump(seconds: float) -> None:
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                app.processEvents()
                time.sleep(0.03)

        pump(2.0)
        first = window.grab().toImage()
        first_value = next((n.value for n in registry.index.values() if n.kind is not None), None)
        pump(2.5)
        second = window.grab().toImage()
        second_value = next((n.value for n in registry.index.values() if n.kind is not None), None)
        changed = sum(
            1
            for y in range(0, first.height(), 2)
            for x in range(0, first.width(), 2)
            if first.pixel(x, y) != second.pixel(x, y)
        )
        total = max(1, (first.width() // 2) * (first.height() // 2))
        logging.info(
            "verify-live: valor %s -> %s; pixels alterados=%d de %d (%.2f%%)",
            first_value, second_value, changed, total, 100.0 * changed / total,
        )
        window.quit_app()
        app.processEvents()
        return 0 if changed else 1

    if args.screenshot:
        # let the first sampling tick reach the UI before capturing
        # Wait for the first completed sampling cycle (LHM via PowerShell can take
        # a few seconds), otherwise the capture shows only N/A placeholders.
        deadline = time.monotonic() + 25.0
        while time.monotonic() < deadline:
            app.processEvents()
            if window.has_values():
                break
            time.sleep(0.05)
        # let the view paint the fresh values before grabbing
        for _ in range(10):
            app.processEvents()
            time.sleep(0.05)
        model = window.model
        logging.info("modelo: %s", [model.data(model.index(i, 1)) for i in range(min(3, model.rowCount()))])
        window.tree.viewport().repaint()
        window.repaint()
        app.processEvents()
        if args.focus:
            logging.info("focus: %s -> %s", args.focus, window.focus_label(args.focus))
            app.processEvents()
            time.sleep(0.2)
        window.grab().save(args.screenshot)
        window.quit_app()          # stop sampler + dispose tray before teardown
        app.processEvents()
        return 0

    autoclose = os.environ.get("RIGLENS_AUTOCLOSE_MS")
    if autoclose:
        QTimer.singleShot(max(500, int(autoclose)), window.close)

    if args.smoke:
        app.processEvents()
        window.close()
        return 0

    return app.exec()
