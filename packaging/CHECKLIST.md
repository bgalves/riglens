# Checklist de validação — RigLens 0.1.0 (VM limpa)

Máquina: ______________________  Windows: __________  Data: __________

## Arranque
- [ ] Duplo-clique em `riglens.exe` abre janela (sem consola)
- [ ] Sem erro de "Qt platform plugin"
- [ ] SmartScreen ultrapassado (se apareceu)
- [ ] Ícone próprio na janela e na taskbar

## Dados
- [ ] CPU aparece **uma única vez**
- [ ] Cada GPU aparece **uma única vez**
- [ ] Com admin: Temperatures/Voltages/Fans/Powers com valores > 0
- [ ] Sem admin: valores `0`/`N/A` (esperado) e sem crash
- [ ] RAM/board listados
- [ ] Discos com uso/livre

## Funcionalidades
- [ ] Ctrl+S grava `.txt` com `RigLens Report` + `Binaries`
- [ ] View ▸ Clear Min/Max reinicia Min/Max
- [ ] View ▸ Status Bar alterna
- [ ] View ▸ Dark Theme alterna e persiste após reiniciar
- [ ] Tools ▸ Options: °C/°F, PT/EN, bandeja, arrancar com Windows
- [ ] Tools ▸ Reiniciar como administrador (UAC) funciona
- [ ] Help ▸ Diagnostics mostra estados e motivo dos N/A
- [ ] Help ▸ About abre

## Bandeja
- [ ] Ícone na bandeja visível
- [ ] Fechar janela minimiza (com notificação única)
- [ ] Duplo-clique reabre
- [ ] Menu: Clear Min/Max, Status Bar, Dark Theme funcionam
- [ ] Sair encerra o processo (confirmar no Task Manager)

## Autostart
- [ ] Ligar "Arrancar com o Windows" → `reg query HKCU\Software\Microsoft\Windows\CurrentVersion\Run /v RigLens`
- [ ] Reiniciar sessão → app arranca
- [ ] Desligar a opção → valor removido do registo

## Estabilidade
- [ ] 10 min aberto sem fugas visíveis (Task Manager: memória estável)
- [ ] CPU da app < 2 % em repouso
- [ ] Fechar e reabrir 3× sem erros

## Notas / falhas encontradas
```
(escrever aqui)
```
