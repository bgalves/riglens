"""Light and dark palettes for the main window."""

from __future__ import annotations

LIGHT = """
QWidget { background: #f5f5f5; color: #1c1c1c; }
QTreeView {
    background: #ffffff; alternate-background-color: #f7f9fb;
    gridline-color: #e2e6ea; selection-background-color: #cfe6ff;
    selection-color: #10233a; border: 1px solid #d7dde3;
}
QHeaderView::section {
    background: #eceff3; color: #24313d; padding: 4px 6px;
    border: 1px solid #d7dde3; font-weight: 600;
}
QStatusBar { background: #eceff3; color: #24313d; }
QMenuBar, QMenu { background: #f0f2f5; }
QMenu::item:selected { background: #cfe6ff; color: #10233a; }
"""

DARK = """
QWidget { background: #1e2227; color: #e6e9ee; }
QTreeView {
    background: #23282e; alternate-background-color: #262c33;
    gridline-color: #313841; selection-background-color: #2f5d8a;
    selection-color: #ffffff; border: 1px solid #313841;
}
QHeaderView::section {
    background: #2a3037; color: #cfd6df; padding: 4px 6px;
    border: 1px solid #313841; font-weight: 600;
}
QStatusBar { background: #23282e; color: #aab3bd; }
QMenuBar, QMenu { background: #23282e; color: #e6e9ee; }
QMenu::item:selected { background: #2f5d8a; color: #ffffff; }
QPushButton, QCheckBox, QRadioButton, QComboBox, QSpinBox, QLineEdit {
    background: #2a3037; color: #e6e9ee; border: 1px solid #3a424c; padding: 3px 8px;
}
QTabWidget::pane { border: 1px solid #313841; }
QDialog { background: #1e2227; }
"""


def stylesheet(dark: bool) -> str:
    return DARK if dark else LIGHT


# Colour per sensor kind, used to paint the small leading square.
KIND_COLORS: dict[str, str] = {
    "temperature": "#e4572e",
    "voltage": "#3f88c5",
    "current": "#9a6ac7",
    "power": "#d9822b",
    "fan": "#2a9d8f",
    "fan_pwm": "#3aa17e",
    "pump_pwm": "#2f7f6b",
    "utilization": "#4c9f70",
    "clock": "#5c7cfa",
    "effective_clock": "#7a8ef7",
    "capacity": "#b08968",
    "level": "#8d99ae",
    "counter": "#6c757d",
    "noise": "#b56576",
    "performance": "#577590",
}
