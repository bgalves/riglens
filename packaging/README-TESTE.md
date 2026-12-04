# RigLens 0.1.0 — pacote de teste (Windows x64)

## 1. Antes de começar

- Windows 10/11 x64 **sem Python nem Qt instalados** (é isso que se quer provar).
- Não precisa de instalar nada para arrancar. Os sensores de CPU (temperaturas, tensões,
  ventoinhas) precisam de **elevação** — passo 3.

## 2. Arrancar

1. Extrair o zip para uma pasta, por exemplo `C:\RigLens-test`.
2. Duplo-clique em **`riglens.exe`**.
3. Confirmar: **abre uma janela**, sem janela de consola, com menus File/View/Tools/Help,
   árvore `Sensor | Value | Min | Max`, ícones e status bar.
4. Se o SmartScreen avisar: *Mais informações ▸ Executar mesmo assim* (o `.exe` não está assinado).

## 3. Valores reais de CPU (uma vez)

1. Fechar a app.
2. Botão direito em `riglens.exe` ▸ **Executar como administrador** (ou usar
   **Tools ▸ Reiniciar como administrador** dentro da app).
3. Confirmar `Elevação: SIM` em **Help ▸ Diagnostics**.

Sem elevação, o grupo do CPU mostra `0 %`/`0,00 W`/`N/A` — é esperado, não é bug.

## 4. O que deve aparecer

| Grupo | Esperado |
|---|---|
| CPU | nome do processador, Utilização total, Clock, Cores, **Temperatures**, **Voltages**, **Fans**, **Powers** |
| Placa/RAM | modelo da board, módulos (capacidade, velocidade) |
| Discos | uso/livre + SMART (se `smartctl` existir) |
| GPU | adaptadores NVIDIA com temp/util/clocks/fan/power/VRAM |
| Bateria | carga/AC (ou "Sem bateria" em desktop) |
| Barra de estado | `Ready` + contagem de sensores |
| Bandeja | ícone com menu Abrir janela / Clear Min/Max / Status Bar / Dark Theme / Sair |

## 5. Testes rápidos

```bat
riglens.exe --doctor          :: relatório para %LOCALAPPDATA%\riglens\riglens.log
riglens.exe --screenshot prova.png
```

- **Ctrl+S** → gravar `.txt` e abrir; deve ter cabeçalho `RigLens Report` e secção `Binaries`.
- **View ▸ Clear Min/Max** → Min/Max voltam a `—`.
- **View ▸ Dark Theme** e **Status Bar** → alternam e persistem após reiniciar.
- **Tools ▸ Options** → °C/°F, idioma PT/EN, minimizar para bandeja, arrancar com o Windows.
- Fechar a janela → minimiza para a bandeja (se ligado); sair por **File ▸ Exit**.

## 6. Se algo falhar

Enviar: `%LOCALAPPDATA%\riglens\riglens.log`, `%LOCALAPPDATA%\riglens\riglens-crash.log` (se existir),
`--doctor` output, versão do Windows e modelo da board.
