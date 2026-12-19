# Acabamento POWER FX: desenho

Data: 19/12/2026. Aprovado em conversa com o Higo (partes 1 e 2).

## Objetivo

Dar ao Power Cut um botão **Acabamento** que deixa uma timeline do DaVinci
com cara de editor premium, estilo **viral energético**: transições e
efeitos de câmera aplicados nos lugares certos, com um clique, direto na
timeline e editáveis depois.

Junto, nasce a biblioteca **POWER FX**, instalada no DaVinci para uso
manual também, com o pacote **Pop Rabisco** (técnicas vistas num post de
referência de motion institucional: polaroid, palavra pop, rabiscos,
número destaque, faixa revelação). A técnica é recriada com cores e fontes
próprias; nenhuma arte ou marca do post entra.

Fora desta entrega (vêm depois, cada uma com o seu desenho): lettering
automático com IA a partir da fala, elementos flutuantes aplicados pelo
botão e o "diretor IA" que junta tudo.

## Como o Higo usa

1. Abre qualquer timeline no DaVinci (feita pelo Power Cut ou à mão).
2. No Power Cut, aba **Acabamento**: escolhe a intensidade **Sutil**,
   **Viral** (padrão) ou **Insano**. Se quiser, aponta a música para casar
   com a batida.
3. **Aplicar**: o Power Cut duplica a timeline como
   `<nome> · Acabamento` e aplica tudo na cópia. A original nunca muda.
4. A tela mostra o resumo (quantas transições e efeitos, de quais tipos).
   **Gerar outra** sorteia uma nova versão numa nova cópia.
5. Ajustes finos são feitos no DaVinci: tudo é Fusion editável.

## Biblioteca POWER FX (primeira leva)

| Tipo | Itens | Pasta no DaVinci |
|---|---|---|
| Transições (no corte) | Whip Pan, Zoom Through, Flash Branco, Glitch RGB, Spin, Slide Blur | `Templates/Edit/Transitions/POWER FX` |
| Efeitos de câmera (no clipe) | Zoom Punch, Tremor, Flash Exposição, RGB Split, Push-In Lento, Blur de Velocidade | `Templates/Edit/Effects/POWER FX` |
| Pop Rabisco (títulos e elementos, uso manual) | Card Polaroid, Palavra Pop, Palavra Partida, Rabiscos (6 formas que se desenham), Número Destaque, Faixa Revelação | `Templates/Edit/Titles/POWER FX` |

Cada item tem controles publicados no Inspector (força, duração, cor,
texto quando houver). Cores padrão: paleta do Power Cut (azul `#0643b1`,
azul claro `#5ec6ff`, laranja de destaque), trocáveis. Fontes seguem a
skill `tipografia`.

Os arquivos `.setting` são **gerados por código** (Python), reaproveitando
o gerador do HIGO MOTION (`hmlua.py`: escrita de macros Lua, easing,
controles publicados), copiado para dentro do repositório do Power Cut.

## Onde cada coisa entra (regras do planejador)

Entradas: lista de clipes da trilha de vídeo principal (início, fim,
duração), batidas da música (opcional), energia de cada clipe, intensidade
e semente.

| Regra | Sutil | Viral | Insano |
|---|---|---|---|
| Parte dos cortes que recebe transição | ~1 em 6 | ~1 em 3 | ~2 em 3 |
| Efeitos de câmera por clipe | só push-in em trechos calmos | punch/tremor nas batidas fortes e trechos de alta energia | quase toda batida forte |

- Corte que cai a até 2 quadros de uma batida tem prioridade para
  transição; com música, zoom punch vai na batida.
- Nunca a mesma transição duas vezes seguidas; nunca dois efeitos de
  impacto em clipes vizinhos no Sutil.
- Clipe com menos de 0,5 s não recebe transição; duração da transição
  limitada a 40% do clipe mais curto do par.
- Push-In Lento só em clipe com mais de 3 s e energia baixa.
- Energia sem Power Cut: amostra rápida de movimento (3 quadros por clipe
  com `frame_metrics`). Na timeline gerada pelo Power Cut, usa a nota já
  calculada.
- Semente: mesma semente e mesma timeline dão o mesmo resultado; **Gerar
  outra** troca a semente.

A saída do planejador é uma lista de ações (`transicao` entre o clipe i e
o i+1 com tipo e duração; `efeito` no clipe i com tipo e parâmetros), sem
tocar no Resolve. Isso permite testar todas as regras sem o DaVinci.

## Arquitetura

| Unidade | Faz | Depende de |
|---|---|---|
| `powerfx/` (gerador) | gera os `.setting` e os `.comp` da biblioteca e instala nas pastas do DaVinci | só Python |
| `hypecut/finishing/planner.py` | regras acima: entra a lista de clipes, sai o plano | nada (puro) |
| `hypecut/finishing/energy.py` | energia por clipe (amostra de movimento ou nota do Power Cut) | `frame_metrics` |
| `hypecut/finishing/applier.py` | duplica a timeline e aplica o plano no Resolve | API do Resolve |
| `bridge.py` | métodos `finishing_plan` (resumo, sem aplicar) e `finishing_apply` | as três acima |
| `renderer/` | aba Acabamento: intensidade, música opcional, Aplicar, Gerar outra, resumo | ponte |

Como o aplicador age no DaVinci (API do Resolve 21.2.1):
- Transição: `TimelineItem.AddTransition({type, category: "fusion",
  position: "end", alignment: "center", duration})` com as transições
  POWER FX. Se uma não puder ser aplicada, usa uma nativa equivalente
  (`category: "simple"`: Cross Dissolve, Dip to Color, Blur Dissolve) e
  conta no resumo como reserva.
- Efeito: `TimelineItem.ImportFusionComp(<arquivo .comp>)` com a
  composição do efeito (MediaIn → efeito → MediaOut) gerada pelo
  `powerfx/`. Push-In Lento pode usar o Dynamic Zoom nativo
  (`DynamicZoomEnabled`/`DynamicZoomEase`) se ficar melhor.

## Riscos e o teste de viabilidade (passo 0)

Antes de construir, um teste rápido num **projeto de testes separado**
(`POWER FX - Testes`, nunca no projeto do cliente) confirma:

1. `AddTransition` com `category: "fusion"` aceita uma transição de
   `Templates/Edit/Transitions/POWER FX` e o nome que ela precisa.
2. `ImportFusionComp` num clipe da timeline aplica a composição
   ligada ao vídeo do clipe (MediaIn/MediaOut certos).
3. Duplicar a timeline por script mantém clipes e áudio.

Se o item 1 falhar, as transições POWER FX viram efeitos na ponta dos
clipes (o mesmo visual feito com `ImportFusionComp` no fim de um clipe e
no começo do outro). Se o 2 falhar, os efeitos viram camadas de ajuste
(Adjustment Clip com Fusion) numa trilha acima. O desenho do planejador
não muda em nenhum dos casos.

## Erros

- Sem timeline aberta ou sem DaVinci: a aba avisa e não aplica nada.
- Falha em um item: segue com os outros; o resumo lista o que falhou.
- Biblioteca não instalada: o Power Cut instala sozinho antes de aplicar
  (o gerador é idempotente).
- A original nunca é tocada; apagar a cópia desfaz tudo.

## Testes

- Planejador: testes unitários para cada regra da tabela (proporção por
  intensidade, sem repetição, clipes curtos, prioridade na batida,
  semente estável).
- Gerador: cada `.setting`/`.comp` gerado é texto Lua bem formado, com os
  controles publicados esperados; teste de instalação numa pasta
  temporária.
- Aplicador: teste contra o Resolve real no projeto de testes, com uma
  timeline de 10 clipes; confere contagem de transições e efeitos
  aplicados.
- Validação final: o Higo aplica numa timeline real (ex.: "carreata") e
  aprova o visual. A referência visual de cada item da biblioteca é
  conferida por quadro renderizado (`get_image`) antes de entregar.

---

## Addendum (19/12/2026): pacotes Cinema Evento e FX Breakdown

Pedido do Higo depois de mais duas referências (análise em
`docs/research/referencias-reels-2026-12-19.md`). Entram na mesma biblioteca e
no mesmo botão.

### Estilos no botão Acabamento

Além da intensidade, o Acabamento ganha **Estilo**:

| Estilo | Transições que o planejador sorteia | Efeitos | Look |
|---|---|---|---|
| **Viral** (padrão) | as 6 da 1ª leva | impacto (punch, tremor, flash, RGB) | nenhum |
| **Cinema Evento** | Whip Pan, Desfoque Rack | Foco Revelação, Câmera na Mão, Push-In Lento | LUT "Cinema Frio" em todos os clipes |
| **FX Breakdown** | Stretch Wipe, Mosaico, Glitch RGB, Flash Branco | One Frame na batida, Minimax, Bolinhas, Pixel Stretch, Ponto de Luz | nenhum |

Regras extras: no Cinema Evento a abertura (1º corte) recebe sempre Whip Pan e o
1º clipe recebe Foco Revelação; no FX Breakdown o One Frame só entra em batida
(ou, sem música, em cortes de clipe com energia alta) e nunca em dois cortes
seguidos.

### Itens novos da biblioteca

| Pacote | Transições | Efeitos | Outros |
|---|---|---|---|
| Cinema Evento | `PFX Desfoque Rack` | `PFX Foco Revelação`, `PFX Câmera na Mão` | LUT `PFX Cinema Frio.cube` (gerada pelo MCP do DaVinci, `generate_lut`) e título `PFX Grão e Vinheta` (uso manual por cima de tudo) |
| FX Breakdown | `PFX Stretch Wipe`, `PFX Mosaico` | `PFX Bolinhas`, `PFX Pixel Stretch`, `PFX Ponto de Luz`, `PFX Minimax`, `PFX One Frame`, `PFX Poeira`, `PFX Partículas` | texturas de poeira geradas no Google Flow (MCP `flow-image`, 0 crédito) salvas junto do template |

O look entra pela API de cor (`TimelineItem.SetLUT(1, caminho)`) e não pelo
Fusion, porque cada clipe só tem uma composição Fusion ativa e ela já pode
estar ocupada por um efeito.

### Fora do alcance do DaVinci

Prédio e objetos em 3D (precisam de Cinema 4D) e o Pixel Sorter verdadeiro
(o Fusion não ordena pixels; entra a aproximação `PFX Pixel Stretch`). Speed
ramp por script não existe na API; fica como ajuste manual.

### Outras IAs

Texturas (poeira, riscos, light leaks) vêm do Google Flow pelo MCP próprio, sem
custo. Codex, Gemini e Antigravity só entram se surgir algo que nem o Fusion nem
o Flow resolvam (por exemplo, overlays em vídeo gerados por IA); não são
necessários para este addendum.
