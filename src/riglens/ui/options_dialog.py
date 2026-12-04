"""Tools ▸ Options dialog (General page)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QRadioButton,
    QVBoxLayout,
)

from ..config import Config
from ..core import autostart, i18n


class OptionsDialog(QDialog):
    def __init__(self, cfg: Config, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Options")
        self.setMinimumWidth(360)
        self.cfg = cfg

        layout = QVBoxLayout(self)

        sources = QGroupBox("Monitorização", self)
        sources_layout = QVBoxLayout(sources)
        self.cb_acpi = QCheckBox("ACPI (zonas térmicas)", sources)
        self.cb_smbus = QCheckBox("SMBus / I²C (requer driver próprio)", sources)
        self.cb_smart = QCheckBox("SMART (discos ATA / NVMe)", sources)
        self.cb_lhm = QCheckBox("LibreHardwareMonitor / OpenHardwareMonitor (WMI)", sources)
        self.cb_hwinfo = QCheckBox("HWiNFO (shared memory)", sources)
        self.cb_lhmlib = QCheckBox("LibreHardwareMonitorLib.dll (leitura directa)", sources)
        self.cb_display = QCheckBox("Mostrar adaptadores gráficos", sources)
        self.cb_acpi.setChecked(cfg.use_acpi)
        self.cb_smbus.setChecked(cfg.use_smbus)
        self.cb_smart.setChecked(cfg.use_smart)
        self.cb_lhm.setChecked(cfg.use_lhm)
        self.cb_hwinfo.setChecked(cfg.use_hwinfo)
        self.cb_lhmlib.setChecked(cfg.use_lhmlib)
        self.cb_display.setChecked(cfg.use_display)
        for box in (self.cb_acpi, self.cb_smbus, self.cb_smart, self.cb_lhm,
                    self.cb_hwinfo, self.cb_lhmlib, self.cb_display):
            sources_layout.addWidget(box)
        layout.addWidget(sources)

        units = QGroupBox("Unidades", self)
        units_layout = QFormLayout(units)
        self.rb_celsius = QRadioButton("Celsius (°C)")
        self.rb_fahrenheit = QRadioButton("Fahrenheit (°F)")
        (self.rb_fahrenheit if cfg.temp_unit else self.rb_celsius).setChecked(True)
        units_layout.addRow(self.rb_celsius)
        units_layout.addRow(self.rb_fahrenheit)
        layout.addWidget(units)

        misc = QGroupBox("Geral", self)
        misc_layout = QVBoxLayout(misc)
        self.cb_updates = QCheckBox("Procurar atualizações ao iniciar", misc)
        self.cb_updates.setChecked(cfg.updates_at_startup)
        misc_layout.addWidget(self.cb_updates)

        self.cb_tray = QCheckBox("Minimizar para a bandeja ao fechar", misc)
        self.cb_tray.setChecked(cfg.minimize_to_tray)
        misc_layout.addWidget(self.cb_tray)

        self.cb_autostart = QCheckBox("Arrancar com o Windows", misc)
        self.cb_autostart.setChecked(cfg.autostart)
        misc_layout.addWidget(self.cb_autostart)

        self.cb_language = QComboBox(misc)
        self.cb_language.addItems([i18n.tr("Português"), i18n.tr("English")])
        self.cb_language.setCurrentIndex(1 if cfg.language.startswith("en") else 0)
        misc_layout.addWidget(self.cb_language)
        layout.addWidget(misc)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply(self) -> None:
        self.cfg.set("USE_ACPI", self.cb_acpi.isChecked())
        self.cfg.set("USE_SMBUS", self.cb_smbus.isChecked())
        self.cfg.set("USE_SMART", self.cb_smart.isChecked())
        self.cfg.set("USE_LHM", self.cb_lhm.isChecked())
        self.cfg.set("USE_HWINFO", self.cb_hwinfo.isChecked())
        self.cfg.set("USE_LHMLIB", self.cb_lhmlib.isChecked())
        self.cfg.set("USE_DISPLAY", self.cb_display.isChecked())
        self.cfg.set("TEMP_UNIT", 1 if self.rb_fahrenheit.isChecked() else 0)
        self.cfg.set("UPDATES", self.cb_updates.isChecked())
        self.cfg.set("MINIMIZE_TO_TRAY", self.cb_tray.isChecked())
        self.cfg.set("AUTOSTART", self.cb_autostart.isChecked())
        new_language = "en" if self.cb_language.currentIndex() == 1 else "pt"
        self.cfg.set("LANGUAGE", new_language)
        self.cfg.save()
        if not autostart.set_enabled(self.cb_autostart.isChecked()):
            self.cb_autostart.setChecked(autostart.is_enabled())
        i18n.configure(new_language)
