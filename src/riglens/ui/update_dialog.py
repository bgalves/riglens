"""Tools ▸ Check For New Version dialog."""

from __future__ import annotations

import json
import urllib.request

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from .. import APP_NAME, __version__
from ..config import Config


class UpdateDialog(QDialog):
    def __init__(self, cfg: Config, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME} Update Checker")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        self.status = QLabel("A verificar…", self)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.detail = QLineEdit(self)
        self.detail.setReadOnly(True)
        layout.addWidget(self.detail)

        buttons = QDialogButtonBox(QDialogButtonBox.Close, self)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

        self._cfg = cfg
        self._check()

    def _check(self) -> None:
        url = self._cfg.get_str("UPDATE_URL").strip()
        if not url:
            self.status.setText(
                f"{APP_NAME} {__version__} — verificação de atualizações não configurada."
            )
            self.detail.setText("Defina UPDATE_URL em riglens.ini para ativar.")
            return
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            latest = str(payload.get("version", "?"))
            self.detail.setText(f"Atual: {__version__}    Mais recente: {latest}")
            if latest and latest != __version__:
                self.status.setText("Está disponível uma nova versão.")
            else:
                self.status.setText(f"Está a utilizar a versão mais recente do {APP_NAME}.")
        except Exception as exc:  # pragma: no cover - network dependent
            self.status.setText("Não foi possível contactar o servidor de atualizações.")
            self.detail.setText(str(exc))
