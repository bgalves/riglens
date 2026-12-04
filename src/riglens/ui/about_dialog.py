"""Help ▸ About dialog."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout

from .. import APP_NAME, __version__


class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        title = QLabel(f"<h3>{APP_NAME}</h3>")
        layout.addWidget(title)

        body = QLabel(
            f"Versão {__version__}<br><br>"
            "Monitor de hardware em Python com interface gráfica.<br>"
            "Monitor de hardware para Windows, escrito em Python com Qt.<br><br>"
            "Lê apenas APIs públicas do sistema e, opcionalmente, a biblioteca "
            "open-source LibreHardwareMonitor. Sem telemetria e sem rede."
        )
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(body)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok, self)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
