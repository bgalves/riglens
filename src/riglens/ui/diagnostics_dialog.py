"""Help ▸ Diagnostics dialog."""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from .. import APP_NAME
from ..config import Config
from ..core.diagnostics import LHM_URL, build_report
from ..core.registry import Registry


class DiagnosticsDialog(QDialog):
    def __init__(self, registry: Registry, cfg: Config, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} — Diagnostics")
        self.resize(760, 520)

        layout = QVBoxLayout(self)

        self.text = QTextEdit(self)
        self.text.setReadOnly(True)
        # Fixed-width only for alignment; system font keeps glyph coverage.
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.text.setPlainText(build_report(registry, cfg))
        layout.addWidget(self.text)

        buttons = QDialogButtonBox(QDialogButtonBox.Close, self)
        download = QPushButton("Abrir página do LibreHardwareMonitor", self)
        download.setToolTip("Open source e gratuito; instala o driver assinado PawnIO")
        download.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(LHM_URL)))
        buttons.addButton(download, QDialogButtonBox.ActionRole)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
