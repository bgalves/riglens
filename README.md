# RigLens

Monitor de hardware para Windows, com interface gráfica em Python/PySide6: uma árvore de
componentes e uma grelha de sensores com **Value / Min / Max**, leitura contínua e
exportação.

O RigLens lê o que o sistema expõe por APIs públicas (WMI/CIM, `psutil`, contadores de
desempenho, NVML) e, opcionalmente, complementa com um driver de leitura de sensores
open-source ([LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor),
MPL-2.0), consumido como biblioteca. **Não está incluído nenhum driver próprio** e nada é
instalado sem consentimento.

## Funcionalidades

- **Árvore agrupada por família**: CPU → memória (módulos SPD adjacentes, total e virtual) →
  armazenamento → GPU → bateria → restantes.
- **Sensores**: temperaturas, tensões, ventoinhas, potências, correntes, relógios,
  utilização, capacidades, larguras de banda, contadores.
- **Discos físicos**: um nó por disco (não por letra), com índice, capacidade, interface,
  tipo, serial, volumes associados, temperaturas, ocupação, utilização, banda e espaço.
- **Mín/Máx** por sensor, com *Clear Min/Max*.
- **Exportar** relatório de texto (`File ▸ Save monitoring data`, `Ctrl+S`).
- **Tema claro/escuro**, barra de estado, bandeja do sistema, arranque com o Windows
  (opcional).
- **Estado honesto**: um sensor que não pode ser lido mostra `N/A` com o motivo
  (ex.: `N/A (admin)`), nunca um valor inventado.
- **Diagnóstico**: `riglens --doctor` imprime o estado de cada fonte de dados.

## Requisitos

- Windows 10/11, Python 3.11+ (validado em 3.13).
- `pip install -e ".[dev,build]"`.

## Executar

```bash
python run_riglens.pyw           # interface gráfica
python -m riglens --doctor       # relatório de diagnóstico no terminal
```

## Construir o executável

```bash
pyinstaller --noconfirm --clean riglens.spec
# gera dist/riglens.exe (GUI, sem consola)
```

## Privacidade

- Nenhuma telemetria, nenhuma chamada de rede por omissão (a verificação de atualizações só
  corre se `UPDATE_URL` estiver definido).
- Configuração e registos ficam em `%LOCALAPPDATA%\riglens\`.
- O repositório não inclui dados da máquina onde foi desenvolvido.

## Estrutura

```
src/riglens/
  app.py           arranque, argumentos, instância única
  config.py        INI de configuração
  core/            registry, sampler, ordenação, dedupe, estatísticas, export
  providers/       cpu, memory, disks, gpu, battery, acpi, lhm, hwinfo, lhmlib
  ui/              janela principal, modelo da árvore, tema, ícones, diálogos, bandeja
tests/             testes unitários e de UI (pytest, offscreen)
packaging/         entrada do PyInstaller e notas de distribuição
vendor/            LibreHardwareMonitorLib.dll (MPL-2.0) + avisos
```

## Licença

MIT — ver `LICENSE`. Componentes de terceiros: ver `NOTICE.md`.