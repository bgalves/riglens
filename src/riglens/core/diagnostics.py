"""Diagnostics: which providers are alive and which CPU categories are missing.

Shown in Help ▸ Diagnostics (GUI) and by ``python -m riglens --doctor`` (developer
terminal). The point is to make capability gaps explicit instead of silent.
"""

from __future__ import annotations

import ctypes
from datetime import datetime

from .. import APP_NAME, __version__
from ..config import Config
from . import pawnio
from .registry import Registry
from .sensor import GROUP_ORDER

LHM_URL = "https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases"

# Categories that only exist with a kernel-backed monitor (LHM/HWiNFO/ACPI).
CPU_SENSOR_CATEGORIES = ("Temperatures", "Voltages", "Fans")

PROVIDER_LABELS = {
    "cpu": "CPU (utilização/clock via psutil+CIM)",
    "memory": "Memória (CIM)",
    "disks": "Discos/SMART (psutil + smartctl)",
    "gpu": "GPU NVIDIA (NVML)",
    "acpi": "ACPI thermal zones",
    "battery": "Bateria/UPS",
    "lhm": "LibreHardwareMonitor (WMI)",
    "lhmlib": "LibreHardwareMonitorLib.dll (directo)",
    "hwinfo": "HWiNFO (shared memory)",
    "demo": "Demo (sintético)",
}


def is_elevated() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # pragma: no cover - non-Windows
        return False


def present_categories(registry: Registry) -> set[str]:
    """Category labels that actually carry sensors, at any depth of the tree."""
    labels: set[str] = set()
    for node in registry.root.walk():
        if node.label in GROUP_ORDER and node.children:
            labels.add(node.label)
    return labels


def missing_categories(registry: Registry) -> list[str]:
    present = present_categories(registry)
    return [category for category in CPU_SENSOR_CATEGORIES if category not in present]


def build_report(registry: Registry, cfg: Config) -> str:
    lines = [
        f"{APP_NAME} {__version__} — Diagnóstico",
        f"Gerado: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Elevação: {'SIM' if is_elevated() else 'não'} "
        "(sem admin, MSR/SMN/SMBus devolvem 0 ou N/A)",
        f"Driver PawnIO: {'SIM' if pawnio.driver_present() else 'não'}",
        f"Instalador PawnIO: {'presente' if pawnio.installer_path().is_file() else 'AUSENTE'} "
        f"({pawnio.installer_path()})",
        "",
        "Providers",
        "---------",
    ]

    for provider in registry.providers:
        state = "OK " if provider.available else "N/A"
        nodes = sum(1 for group in registry.provider_nodes.get(provider.name, [])
                    for node in group.walk() if node.kind is not None)
        label = PROVIDER_LABELS.get(provider.name, provider.name)
        line = f"  [{state}] {provider.name:<8} {label}"
        if nodes:
            line += f" — {nodes} sensores"
        lines.append(line)
        if not provider.available and provider.reason:
            lines.append(f"         motivo: {provider.reason}")

    top = [child.label for child in registry.root.children]
    lines += [
        "",
        "Hardware na árvore",
        "------------------",
        ("  " + ", ".join(top)) if top else "  (nenhum)",
        "",
        f"Total de sensores: {registry.sensor_count()}",
    ]

    missing = missing_categories(registry)
    if missing:
        lines += [
            "",
            "Categorias de CPU em falta",
            "--------------------------",
            f"  {', '.join(missing)}",
            "",
            "Como obter (grátis, sem pagar assinatura de driver):",
            "  1. Instalar o driver PawnIO (assinado, incluído em vendor/PawnIO):",
            "     Tools ▸ Instalar driver PawnIO (ou correr PawnIO_setup.exe -install -silent).",
            "  2. Reiniciar o RigLens como administrador (Tools ▸ Reiniciar como administrador).",
            "  3. Reabrir o RigLens; estes grupos passam a mostrar valores reais.",
            f"     Driver oficial: {pawnio.DOC_URL} · LHM: {LHM_URL}",
            "",
            "Alternativa: HWiNFO com Settings ▸ Shared Memory Support ligado.",
        ]
    else:
        lines += ["", "Categorias de CPU: completas (temperaturas, tensões e ventoinhas presentes)."]

    if not registry.index:
        lines += ["", "AVISO: nenhum sensor detetado — verifique permissões e se os drivers estão acessíveis."]

    return "\n".join(lines)
