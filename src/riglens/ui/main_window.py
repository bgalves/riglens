"""Main window: menus, tree view, status bar and sampling loop."""

from __future__ import annotations

import logging

from PySide6.QtCore import QModelIndex, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QTreeView,
)

from .. import APP_NAME, __version__
from ..config import Config
from ..core.export import save_report
from ..core.registry import Registry
from ..core.sampler import Sampler, StatsKeeper
from ..core import elevate, pawnio
from ..core.diagnostics import missing_categories
from ..core.i18n import tr
from .about_dialog import AboutDialog
from .diagnostics_dialog import DiagnosticsDialog
from .icons import app_icon
from .options_dialog import OptionsDialog
from .sensor_model import SensorModel
from .tray import TrayController
from .theme import stylesheet
from .update_dialog import UpdateDialog


class MainWindow(QMainWindow):
    def __init__(self, cfg: Config, registry: Registry, parent=None, interactive: bool = True,
                 start_sampler: bool = True) -> None:
        super().__init__(parent)
        self.cfg = cfg
        self.registry = registry
        self.keeper = StatsKeeper(registry)
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.setWindowIcon(app_icon())
        self.resize(860, 640)

        self.tree = QTreeView(self)
        self.model = SensorModel(registry.root, self.keeper.stats, cfg.temp_unit)
        self.tree.setModel(self.model)
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setSortingEnabled(False)
        self.tree.setIconSize(QSize(16, 16))
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for col, width in ((1, 110), (2, 110), (3, 110)):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            header.resizeSection(col, width)
        self.setCentralWidget(self.tree)

        self._build_menus()
        self._build_status_bar()
        self.apply_theme()
        self.tree.expandAll()

        self._force_quit = False
        self.tray = TrayController(self)

        self.sampler = None
        if start_sampler:
            self.sampler = Sampler(registry, cfg.interval_ms, self)
            self.sampler.snapshot.connect(self._on_snapshot)
            self.sampler.start()

        self._restore_geometry()
        if interactive:
            QTimer.singleShot(400, self._maybe_prompt_elevation)

    # ------------------------------------------------------------------ menus
    def _build_menus(self) -> None:
        bar = self.menuBar()

        file_menu = bar.addMenu("&File")
        save = QAction("Save Monitoring data\tCtrl+S", self)
        save.setShortcut(QKeySequence.Save)
        save.triggered.connect(self.save_monitoring_data)
        file_menu.addAction(save)
        file_menu.addSeparator()
        quit_action = QAction(tr("E&xit"), self)
        quit_action.triggered.connect(self.quit_app)
        file_menu.addAction(quit_action)

        view_menu = bar.addMenu("&View")
        self.action_clear = QAction(tr("Clear Min/Max"), self)
        self.action_clear.triggered.connect(self.clear_min_max)
        view_menu.addAction(self.action_clear)
        self.action_status = QAction(tr("Status Bar"), self, checkable=True)
        self.action_status.setChecked(True)
        self.action_status.triggered.connect(self._toggle_status_bar)
        view_menu.addAction(self.action_status)
        self.action_dark = QAction(tr("Dark Theme"), self, checkable=True)
        self.action_dark.setChecked(self.cfg.dark_theme)
        self.action_dark.triggered.connect(self._toggle_dark)
        view_menu.addAction(self.action_dark)

        tools_menu = bar.addMenu("&Tools")
        options = QAction(tr("Options"), self)
        options.triggered.connect(self.open_options)
        tools_menu.addAction(options)
        check_version = QAction(tr("Check For New Version"), self)
        check_version.triggered.connect(self.check_new_version)
        tools_menu.addAction(check_version)
        check_driver = QAction(tr("Check for Driver Updates"), self)
        check_driver.triggered.connect(self.check_driver_updates)
        tools_menu.addAction(check_driver)
        tools_menu.addSeparator()
        elevate_action = QAction(tr("Reiniciar como administrador"), self)
        elevate_action.triggered.connect(self.restart_elevated)
        tools_menu.addAction(elevate_action)

        driver_action = QAction(tr("Instalar driver PawnIO…"), self)
        driver_action.triggered.connect(self.install_pawnio)
        tools_menu.addAction(driver_action)

        help_menu = bar.addMenu("&Help")
        diagnostics = QAction(tr("Diagnostics…"), self)
        diagnostics.triggered.connect(self.show_diagnostics)
        help_menu.addAction(diagnostics)
        help_menu.addSeparator()
        about = QAction(tr("&About") + " " + APP_NAME + "...", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    def _build_status_bar(self) -> None:
        self.status_label = QLabel("Ready")
        self.statusBar().addWidget(self.status_label)
        self.count_label = QLabel("")
        self.statusBar().addPermanentWidget(self.count_label)
        self._update_counts()

    # ----------------------------------------------------------------- actions
    def save_monitoring_data(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Monitoring data", f"{APP_NAME}.txt", "HWM Files (*.txt);;All Files (*.*)"
        )
        if not path:
            return
        try:
            save_report(path, self.registry.root, self.cfg.temp_unit)
            self.status_label.setText(f"Guardado: {path}")
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, f"Falha ao guardar:\n{exc}")

    def focus_label(self, needle: str) -> bool:
        """Expand + scroll to the first row whose label contains ``needle``."""
        needle = needle.lower()

        def walk(parent):
            for row in range(self.model.rowCount(parent)):
                index = self.model.index(row, 0, parent)
                node = index.internalPointer()
                if node is not None and needle in (node.label or "").lower():
                    return index
                found = walk(index)
                if found is not None:
                    return found
            return None

        index = walk(QModelIndex())
        if index is None:
            return False
        parent = index.parent()
        while parent.isValid():
            self.tree.expand(parent)
            parent = parent.parent()
        self.tree.expand(index)
        self.tree.scrollTo(index, QAbstractItemView.PositionAtTop)
        self.tree.setCurrentIndex(index)
        return True

    def has_values(self) -> bool:
        """True only after the first sampling cycle actually emitted a snapshot.

        (Checking node.value is wrong: static providers like memory set values at
        build time, so the check would pass before any live reading arrived.)
        """
        return bool(getattr(self, "_got_snapshot", False))

    def clear_min_max(self) -> None:
        self.keeper.clear()
        self.model.refresh_all()
        self.status_label.setText("Min/Max limpos")

    def _stop_sampler(self) -> None:
        sampler = getattr(self, "sampler", None)
        if sampler is None:
            return
        sampler.stop()
        # A provider may be blocked inside a PowerShell query; killing the thread
        # with the object still alive would abort the process (0xC0000409).
        if not sampler.wait(10000):
            sampler.terminate()
            sampler.wait(3000)

    def quit_app(self) -> None:
        self._force_quit = True
        self.close()

    def _toggle_status_bar(self, checked: bool) -> None:
        self.statusBar().setVisible(checked)
        tray = getattr(self, "tray", None)
        if tray is not None:
            tray.sync_theme_checks()

    def _toggle_dark(self, checked: bool) -> None:
        self.cfg.set("DARKTHEME", checked)
        self.cfg.save()
        self.apply_theme()

    def apply_theme(self) -> None:
        self.setStyleSheet(stylesheet(self.cfg.dark_theme))
        tray = getattr(self, "tray", None)
        if tray is not None:
            tray.sync_theme_checks()

    def open_options(self) -> None:
        dialog = OptionsDialog(self.cfg, self)
        if dialog.exec() == OptionsDialog.Accepted:
            dialog.apply()
            self.rebuild()

    def check_new_version(self) -> None:
        UpdateDialog(self.cfg, self).exec()

    def check_driver_updates(self) -> None:
        QMessageBox.information(
            self,
            APP_NAME,
            "Os controladores usados são os do sistema (WMI, SMART, NVML).\n"
            "Não existe um controlador próprio para atualizar.",
        )

    def _maybe_prompt_elevation(self) -> None:
        if not self.cfg.ask_elevate:
            return
        needs_admin = any(node.admin_only for node in self.registry.index.values())
        if not pawnio.driver_present():
            answer = QMessageBox.question(
                self,
                APP_NAME,
                "O driver PawnIO (gratuito, assinado) ainda não está instalado — sem ele "
                "não há temperaturas, tensões nem potências de CPU.\n\nInstalar agora?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if answer == QMessageBox.Yes:
                self.install_pawnio()
            else:
                self.cfg.set("ASK_ELEVATE", 0)
                self.cfg.save()
            return

        if elevate.is_admin():
            return
        if not needs_admin:
            return
        answer = QMessageBox.question(
            self,
            APP_NAME,
            "Sem elevação, as temperaturas, tensões e potências do CPU ficam N/A "
            "(só o driver em ring-0 lê MSR/SMN/SMBus).\n\nReiniciar agora como administrador?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer == QMessageBox.Yes:
            self.restart_elevated()
        else:
            self.cfg.set("ASK_ELEVATE", 0)
            self.cfg.save()
            self.status_label.setText(
                tr("Ready") + " — CPU N/A (admin). " + tr("Diagnostics…") + " (Help)"
            )

    def install_pawnio(self) -> None:
        if pawnio.driver_present():
            QMessageBox.information(
                self, APP_NAME, "O driver PawnIO já está instalado."
            )
            return
        setup = pawnio.installer_path()
        if not setup.is_file():
            QMessageBox.warning(
                self,
                APP_NAME,
                "Instalador não encontrado em: " + str(setup) + " — descarregue de " + pawnio.DOC_URL,
            )
            return
        answer = QMessageBox.question(
            self,
            APP_NAME,
            "O driver PawnIO (assinado por namazso.eu) é o backend de leitura de "
            "MSR/SMN usado pelo LibreHardwareMonitor.\n\n"
            "É gratuito e será pedido UAC. Instalar agora?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer != QMessageBox.Yes:
            return
        if pawnio.install_silent():
            QMessageBox.information(
                self,
                APP_NAME,
                "Instalador lançado. Aceite o UAC e, quando terminar, reabra o RigLens "
                "como administrador (Tools ▸ Reiniciar como administrador).",
            )
        else:
            QMessageBox.warning(self, APP_NAME, "Não foi possível lançar o instalador.")

    def restart_elevated(self) -> None:
        if elevate.is_admin():
            QMessageBox.information(self, APP_NAME, "Já está a correr como administrador.")
            return
        if elevate.relaunch_elevated():
            self.quit_app()
        else:
            QMessageBox.warning(
                self, APP_NAME, "Elevação recusada ou indisponível. Nada foi alterado."
            )

    def show_diagnostics(self) -> None:
        DiagnosticsDialog(self.registry, self.cfg, self).exec()

    def show_about(self) -> None:
        AboutDialog(self).exec()

    # ---------------------------------------------------------------- sampling
    def _on_snapshot(self, values: dict) -> None:
        self._got_snapshot = True
        if not getattr(self, "_logged_first", False):
            logging.info("primeiro snapshot: %d valores", len(values))
            self._logged_first = True
        self.keeper.apply(values)
        if not getattr(self, "_logged_apply", False):
            filled = [(n.label, n.value) for n in self.registry.index.values() if n.value is not None]
            logging.info("apos apply: %d nos com valor; ex=%s", len(filled), filled[:3])
            self._logged_apply = True
        self.model.refresh_all()
        self._update_counts()

    def _update_counts(self) -> None:
        total = len(self.registry.index)
        self.count_label.setText(f"{total} nós")
        tray = getattr(self, "tray", None)
        if tray is not None:
            tray.set_tooltip(f"{APP_NAME} — {total} sensores")
        missing = missing_categories(self.registry)
        kernel_ok = any(
            provider.available and provider.name in {"lhmlib", "lhm", "hwinfo"}
            for provider in self.registry.providers
        )
        if not total:
            self.status_label.setText(tr("Sem sensores disponíveis"))
        elif missing and not pawnio.driver_present():
            self.status_label.setText(
                tr("Ready") + " — CPU " + "/".join(missing)
                + ": Tools ▸ Instalar driver PawnIO (grátis)"
            )
        elif missing and kernel_ok and not elevate.is_admin():
            self.status_label.setText(
                tr("Ready") + " — CPU " + "/".join(missing)
                + ": " + tr("Reiniciar como administrador") + " (Tools)"
            )
        elif missing and not kernel_ok and "demo" not in {p.name for p in self.registry.providers}:
            self.status_label.setText(
                tr("Ready") + " — CPU " + "/".join(missing)
                + ": Help ▸ " + tr("Diagnostics…") + " (LHM)"
            )
        else:
            self.status_label.setText(tr("Ready"))

    def rebuild(self) -> None:
        """Rebuild providers after an options change."""
        self._stop_sampler()
        self.registry.providers = self.registry.providers  # keep object identity
        self.registry.build()
        self.keeper = StatsKeeper(self.registry)
        self.model.set_root(self.registry.root, self.cfg.temp_unit)
        self.tree.expandAll()
        self.sampler = Sampler(self.registry, self.cfg.interval_ms, self)
        self.sampler.snapshot.connect(self._on_snapshot)
        self.sampler.start()
        self._update_counts()

    # --------------------------------------------------------------- geometry
    def _restore_geometry(self) -> None:
        settings = QSettings("riglens", "riglens")
        geometry = settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if (
            not self._force_quit
            and self.cfg.minimize_to_tray
            and self.tray.available
        ):
            self.hide()
            self.tray.notify_once(
                "O RigLens continua a monitorizar. Duplo-clique no ícone para reabrir, "
                "ou Sair no menu da bandeja."
            )
            event.ignore()
            return

        self._stop_sampler()
        self.tray.dispose()
        settings = QSettings("riglens", "riglens")
        settings.setValue("geometry", self.saveGeometry())
        self.registry.close()
        super().closeEvent(event)
