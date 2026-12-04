"""Bandeja (tray) — ícone, menu e ciclo mostrar/ocultar."""

from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .. import APP_NAME
from ..core.i18n import tr


class TrayController:
    """Owns the tray icon; falls back to a no-op when the shell has no tray."""

    def __init__(self, window) -> None:
        self.window = window
        self.available = QSystemTrayIcon.isSystemTrayAvailable()
        self.icon = None
        self._notified = False

        if not self.available:
            return

        self.icon = QSystemTrayIcon(window.windowIcon(), window)
        self.icon.setToolTip(APP_NAME)
        self.icon.setContextMenu(self._build_menu())
        self.icon.activated.connect(self._on_activated)
        self.icon.show()

    def _build_menu(self) -> QMenu:
        menu = QMenu(self.window)

        show = QAction(tr("Abrir janela"), menu)
        show.triggered.connect(self.show_window)
        menu.addAction(show)
        menu.addSeparator()

        clear = QAction(tr("Clear Min/Max"), menu)
        clear.triggered.connect(self.window.clear_min_max)
        menu.addAction(clear)

        self.action_status = QAction(tr("Status Bar"), menu, checkable=True)
        self.action_status.setChecked(self.window.action_status.isChecked())
        self.action_status.triggered.connect(self.window.action_status.trigger)
        menu.addAction(self.action_status)

        self.action_dark = QAction(tr("Dark Theme"), menu, checkable=True)
        self.action_dark.setChecked(self.window.action_dark.isChecked())
        self.action_dark.triggered.connect(self.window.action_dark.trigger)
        menu.addAction(self.action_dark)

        menu.addSeparator()
        quit_action = QAction(tr("Sair"), menu)
        quit_action.triggered.connect(self.window.quit_app)
        menu.addAction(quit_action)
        return menu

    def _on_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.DoubleClick, QSystemTrayIcon.Trigger):
            self.toggle_window()

    def toggle_window(self) -> None:
        if self.window.isVisible():
            self.window.hide()
        else:
            self.show_window()

    def show_window(self) -> None:
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def set_tooltip(self, text: str) -> None:
        if self.icon is not None:
            self.icon.setToolTip(text)

    def sync_theme_checks(self) -> None:
        if self.icon is None:
            return
        self.action_status.setChecked(self.window.action_status.isChecked())
        self.action_dark.setChecked(self.window.action_dark.isChecked())

    def notify_once(self, message: str) -> None:
        """Inform the user the app is still running (only the first time)."""
        if self.icon is None or self._notified:
            return
        self._notified = True
        self.icon.showMessage(APP_NAME, message, QSystemTrayIcon.Information, 4000)

    def dispose(self) -> None:
        if self.icon is not None:
            self.icon.hide()
            self.icon = None
