# Roadmap do RigLens

Documento vivo: cada item marcado está implementado **e** verificado por testes ou por
execução real da aplicação.

## 1. Base

- [x] Janela principal (Qt), árvore + grelha Value/Min/Max, barra de estado.
- [x] Modelo de sensores com atualização incremental (sem perder seleção/expansão).
- [x] Tema claro/escuro, ícones desenhados em `QPainter`.
- [x] Instância única; bandeja; arranque automático opcional.
- [x] Exportação de relatório em texto.

## 2. Fontes de dados

- [x] CPU: modelo, núcleos, relógios, utilização (CIM + `psutil`).
- [x] Memória: módulos SPD, total e virtual (CIM).
- [x] Discos: discos físicos (CIM), volumes (`psutil`), SMART (`smartctl` quando presente),
      contadores `\PhysicalDisk(n)` para ocupação/banda.
- [x] GPU: NVML (temperatura, utilização, memória, potência).
- [x] Bateria / UPS.
- [x] LibreHardwareMonitor via DLL (temperaturas, tensões, ventoinhas, potências).
- [x] HWiNFO por shared memory (quando ligado).
- [x] ACPI thermal zones (quando expostas).

## 3. Qualidade

- [x] `--doctor`: estado de cada provider e contagem de sensores.
- [x] Valores não lidos aparecem como `N/A` com motivo (nunca valores falsos).
- [x] Testes: registry, ordenação, dedupe, export, config, refresh, UI smoke.
- [ ] Empacotamento assinado (fora de âmbito: sem custos).
- [ ] Localização completa (PT/EN) — estrutura `i18n` preparada.

## 4. Ideias

- [ ] Histórico gráfico por sensor.
- [ ] Alertas (limiar de temperatura).
- [ ] Mapeamento de sensores por serial em discos com modelo idêntico (requer `smartctl`).