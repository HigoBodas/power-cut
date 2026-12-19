# POWER FX — teste de viabilidade (19/12/2026)

DaVinci Resolve Studio 21.2.1, projeto `POWER FX - Testes`, timeline 24 fps, clipe C9252.MP4 (carreata, só leitura).
Script: `scripts/powerfx_viabilidade.py`.

| Ponto | Resultado | Decisão |
|---|---|---|
| Transição Fusion própria por script | **funciona**: `AddTransition({"type": "PFX Teste Flash", "category": "fusion", "position": "end", "alignment": "center", "duration": 12})` | `type` = nome do arquivo `.setting` sem extensão (sem a pasta `POWER FX/`). Não precisou reiniciar o Resolve. |
| Efeito por `ImportFusionComp(.comp)` | **funciona** depois da correção abaixo | Caminho principal; reservas não usadas. |
| `DuplicateTimeline` mantém os clipes | **funciona** | — |
| Flash visível no meio da transição | **funciona** depois da correção do seno | — |

## Duas correções que o teste revelou

1. **O seno das expressões do Fusion é em radianos**, não em graus. `sin(180*p)` oscilava entre −2,7 e 5 e deixava o quadro preto.
   `registro.pico()` agora usa `sin(3.14159265*p)`. **Regra para todas as tarefas:** qualquer `sin`/`cos` em expressão (`IE(...)`) recebe radianos.
2. **No `.comp`, o MediaOut1 não pode ligar em `NOME_DA_MACRO.Output`**: essa saída não existe e o MediaOut1 fica solto (quadro preto).
   A ligação vai na ferramenta interna que a `MainOutput1` da macro aponta (`comp._saida_principal`). A entrada já ia na ferramenta interna (Task 1, rodada 1).

## Observação

`ImportFusionComp` deixou a comp importada ativa como `Composition 1`, sem comp padrão a mais nesse clipe.
