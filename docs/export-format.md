# Formato do relatório exportado

`File ▸ Save monitoring data…` (`Ctrl+S`) grava um ficheiro de texto simples com três blocos.

```
RigLens Report
Generated	2026-12-04 18:20:11
Version	0.1.0
Windows	10.0.26100
Elevated	no

Hardware
CPU	AMD Ryzen 7 3700X 8-Core Processor
Memory (Micro-Star … MAG B550M MORTAR WIFI)	32 GB
Discos	3
Disco #0: TOSHIBA HDWD110	931,5 GB
GPU	NVIDIA GeForce RTX 2060

Sensors
Sensor	Value	Min	Max
AMD Ryzen 7 …|Temperatures|CPU (Tctl/Tdie)	48,2 °C	44,1 °C	61,7 °C
…
```

## Regras

- Uma linha por sensor, campos separados por tabulação.
- O caminho do sensor usa `|` entre níveis da árvore.
- Valores não disponíveis aparecem como `N/A` e o motivo entre parênteses quando existe
  (ex.: `N/A (admin)`).
- Unidades e casas decimais vêm do próprio sensor; o separador decimal segue o locale.
- O bloco `Hardware` lista apenas os componentes presentes na máquina — nunca uma lista fixa.