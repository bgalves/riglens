# Componentes de terceiros — RigLens

O código do RigLens é MIT (ver `LICENSE`). O projeto usa, como dependência, os seguintes
componentes, sem os modificar:

## LibreHardwareMonitorLib.dll — MPL-2.0

- Projeto: https://github.com/LibreHardwareMonitor/LibreHardwareMonitor
- Licença: Mozilla Public License 2.0
- Uso: biblioteca consumida em processo (leitura de sensores que exigem acesso de baixo
  nível). Nenhum ficheiro do projeto foi alterado.
- Cópia da licença e avisos: `vendor/LibreHardwareMonitor/`.

## PySide6 / Qt for Python — LGPL-3.0

- Projeto: https://doc.qt.io/qtforpython/
- Uso: interface gráfica (biblioteca dinâmica, sem modificações).

## psutil — BSD-3-Clause

- Projeto: https://github.com/giampaolo/psutil
- Uso: métricas de sistema e volumes.

## nvidia-ml-py — BSD-3-Clause

- Projeto: https://github.com/NVIDIA/nvidia-ml-py
- Uso: leitura de GPUs NVIDIA via NVML.

## smartmontools (opcional, não incluído)

- Projeto: https://www.smartmontools.org/ — GPL-2.0
- Uso: se `smartctl` estiver instalado, é invocado como processo externo para ler SMART.
  Sem ele, a aplicação continua a funcionar e mostra `N/A` nos campos correspondentes.

## Marcas

Nenhum ícone, texto, marca ou binário de software comercial de monitorização foi copiado
para este repositório. Os ícones são desenhados em código (`src/riglens/ui/icons.py`).
Os nomes de fabricantes (AMD, NVIDIA, Kingston, Toshiba, …) aparecem apenas como dados
lidos do próprio hardware.