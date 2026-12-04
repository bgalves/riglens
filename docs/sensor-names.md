# Nomes e unidades dos sensores

Os rótulos seguem a convenção habitual dos monitores de hardware para Windows, de modo a que
os valores sejam reconhecíveis: `CPU (Tctl/Tdie)`, `Core #0`, `DIMM`, `Read Rate`,
`Free Space`, `% Disk Time`.

## Grupos por categoria

| Grupo | Conteúdo | Unidade típica |
|---|---|---|
| Temperatures | temperaturas de CPU, GPU, discos, board | °C |
| Voltages | tensões de núcleo e rail | V |
| Fans / Fans PWM | rotação e duty | RPM / % |
| Currents | correntes | A |
| Powers | potências | W |
| Clocks / Effective Clocks | relógios | MHz |
| Utilization | ocupação | % |
| Capacities | espaço total/livre | GB |
| Levels | níveis (ocupação, carga) | % |
| Bandwidth | tráfego de disco/rede | MB/s |
| Counters | contadores SMART e afins | — |

## Aplicação (`riglens`)

- `SensorKind` define a unidade, casas decimais e cor de cada categoria.
- `core/ordering.py` agrupa os componentes por família (CPU, memória, disco, GPU, bateria,
  restantes) e ordena dentro da família.
- `core/dedupe.py` funde o mesmo componente reportado por fontes diferentes e mantém peças
  físicas distintas que partilham o mesmo nome de modelo.