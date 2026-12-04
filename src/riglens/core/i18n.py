"""Minimal PT/EN translation layer.

Strings are keyed by their Portuguese source text, so call sites stay readable
and any missing key simply falls back to Portuguese. Long help paragraphs stay
PT-only on purpose (documented in README).
"""

from __future__ import annotations

_current = "pt"

PT_TO_EN: dict[str, str] = {
    # menus
    "File": "File",
    "View": "View",
    "Tools": "Tools",
    "Help": "Help",
    "E&xit": "E&xit",
    "Clear Min/Max": "Clear Min/Max",
    "Status Bar": "Status Bar",
    "Dark Theme": "Dark Theme",
    "Check For New Version": "Check For New Version",
    "Check for Driver Updates": "Check for Driver Updates",
    "Diagnostics…": "Diagnostics…",
    "Reiniciar como administrador": "Restart as administrator",
    "Abrir janela": "Open window",
    "Sair": "Quit",
    # columns
    "Sensor": "Sensor",
    "Value": "Value",
    "Min": "Min",
    "Max": "Max",
    # options dialog
    "Monitorização": "Monitoring",
    "ACPI (zonas térmicas)": "ACPI (thermal zones)",
    "SMBus / I²C (requer driver próprio)": "SMBus / I²C (requires own driver)",
    "SMART (discos ATA / NVMe)": "SMART (ATA / NVMe disks)",
    "Mostrar adaptadores gráficos": "Show graphics adapters",
    "Unidades": "Units",
    "Celsius (°C)": "Celsius (°C)",
    "Fahrenheit (°F)": "Fahrenheit (°F)",
    "Geral": "General",
    "Procurar atualizações ao iniciar": "Check for updates at startup",
    "Minimizar para a bandeja ao fechar": "Minimize to tray on close",
    "Arrancar com o Windows": "Start with Windows",
    "Idioma": "Language",
    "Português": "Portuguese",
    "English": "English",
    # about / update / diagnostics
    "Versão": "Version",
    "A verificar…": "Checking…",
    "Verificar agora": "Check now",
    "Fechar": "Close",
    "Diagnostics": "Diagnostics",
    "Providers": "Providers",
    "Hardware na árvore": "Hardware in tree",
    "Total de sensores": "Total sensors",
    "Grupos na árvore": "Groups in tree",
    "Categorias de CPU em falta": "Missing CPU categories",
    "Categorias de CPU: completas (temperaturas, tensões e ventoinhas presentes).":
        "CPU categories: complete (temperatures, voltages and fans present).",
    "motivo": "reason",
    "Ready": "Ready",
    "Sem sensores disponíveis": "No sensors available",
    "Min/Max limpos": "Min/Max cleared",
    "Guardado": "Saved",
    "Abrir página do LibreHardwareMonitor": "Open LibreHardwareMonitor page",
    # data labels emitted by providers
    "Discos": "Disks",
    "Bateria": "Battery",
    "Memória": "Memory",
    "Utilização total": "Total utilization",
    "Utilização": "Utilization",
    "Temperatura": "Temperature",
    "Tensão": "Voltage",
    "Ventoinha": "Fan",
    "Capacidade": "Capacity",
    "Velocidade": "Speed",
    "Livre": "Free",
    "Núcleo": "Core",
    "Carga": "Charge",
    "Alimentação AC": "AC power",
    "Sem bateria": "No battery",
    "Sem discos acessíveis": "No accessible disks",
    "Sem módulos detetados": "No modules detected",
    "Sem GPU detetada": "No GPU detected",
    "Zonas térmicas indisponíveis": "Thermal zones unavailable",
}

EN_TO_PT = {value: key for key, value in PT_TO_EN.items() if value}


def configure(language: str) -> None:
    global _current
    _current = "en" if str(language).lower().startswith("en") else "pt"


def current() -> str:
    return _current


def tr(text: str) -> str:
    if _current == "en":
        return PT_TO_EN.get(text, text)
    return text
