# Plano PowerCut — Fase 1 (DaVinci Resolve) → Fase 2 (Premiere Pro)

Documento vivo. Atualizado a cada rodada de implementação/validação.
Legenda de status:

- ✅ **Validado** — implementado, testado manualmente pelo usuário contra
  um projeto real, funcionando.
- 🟡 **Implementado, aguardando validação manual** — código pronto,
  commitado, testes automatizados passando, mas o usuário ainda não
  testou na prática (ou testou parcialmente).
- 🔵 **Em desenho/pesquisa** — decisão de arquitetura ou pesquisa feita,
  código ainda não escrito.
- ⚪ **Planejado, não iniciado**

---

## 🧩 Hooks validados (catálogo reutilizável)

Componentes/padrões testados e confirmados funcionando de verdade —
reaproveitar em vez de reconstruir do zero em tarefas futuras.

| Hook | Onde está | Contexto de reuso |
|---|---|---|
| Toggle escuro c/ sparkle (Uiverse `nasty-moth-15` adaptado) | `renderer/index.html` + `renderer/styles/*.css` (classe `.toggle-cont`) | Qualquer switch/toggle novo na UI — variáveis `--primary`/`--dark`/`--gray` já mapeadas pra paleta do projeto |
| `.text-blur-flip` (blur+fade em troca de texto) | `renderer/scripts/interactions.js` (`updateTextWithBlur`) | Qualquer texto dinâmico que muda com interação (status, descrições) |
| `BezierSpline` com `KeyFrames`/`LH`/`RH`/`Flags` (animação real em Fusion `.setting`) | `docs/research/templates-resolve/legenda-blur-flip.setting` | Qualquer template Fusion futuro que precise animar um valor — **NÃO usar `AnimCurves`, não existe** (erro já cometido e corrigido uma vez) |
| Empacotamento `.drfx` (zip renomeado, `Edit/Titles/` + `.setting` + thumbnail 426×240px) | `docs/research/templates-resolve/*.drfx` | Qualquer título/macro Fusion novo que precise virar instalável |
| Tool ID correto `ChannelBoolean` (singular) | usado em `titulo-glitch-neon.setting` | Referência pra não repetir erro de nome de tool Fusion |

---

## Checkpoint 2026-09-08 — decisões tomadas

- **Estilo visual definitivo pras 5 telas reais**: mesclar Premium
  Dark/Glass (base geral, protótipo Config) com toques neumórficos só
  em superfícies decorativas (cards, wordmark) — não neumorfismo puro
  em tudo.
- **Wordmark oficial**: variante "Paleta do Projeto" (laranja `#FF512F`
  → dourado `#F09819` → azul claro `#5EC6FF` → azul escuro `#0643B1`),
  não a variante "Tributo DaVinci".
- Checklist completo revisado — ver tabela apresentada ao usuário no
  chat em 2026-09-08 (19 itens, a maioria dos novos ✅/🟡 depende de
  teste manual do usuário, não de mais código).

## Checkpoint 2026-09-08 (fim da sessão) — redesenho aplicado e verificado

Commit `63e44d1` aplicou o estilo mesclado (premium dark/glass +
neumorfismo decorativo + wordmark laranja/azul animado) nas 5 telas
reais. Verificado AO VIVO por mim (Claude), navegando de verdade no
app rodando (`npm start`), não só confiando no relatório:

- ✅ **Confirmado visualmente**: Home, Wizard Scope, Config/Review,
  Captions (com o novo seletor "Blur Flip (Transição Suave)" real),
  Organizador de Mídia. Wordmark com gradiente animado funcionando no
  header em todas. Toggles no estilo Uiverse consistentes. Botões de
  ação sempre sólidos/alto contraste (nenhum neumorfismo em controle
  funcional).
- ⚠️ **Não reconfirmado visualmente**: telas de Processo (progresso) e
  Resultado — checar isso exigiria rodar uma análise real (pesada,
  ~545% CPU) contra o projeto do usuário, e ele estava de saída pra
  descansar. O CSS reaproveita os mesmos tokens já validados nas outras
  telas, então o risco é baixo, mas fica como primeiro item a olhar
  quando o usuário voltar.
- ⚠️ Antigravity fez UM commit único pra tudo (`63e44d1`) em vez de um
  por tela como foi pedido — não é grave (testes passam, git limpo),
  mas significa que reverter uma tela isolada exigiria edição manual,
  não um simples `git revert` de um commit específico.
- `pytest -q`: 79 passed, 0 failures (confirmado por mim, não só pelo
  relatório).

**Próximos passos quando o usuário voltar**: (1) testar Processo/
Resultado visualmente, (2) validar manualmente Ritmo de Referência e
Organizador de Mídia contra o projeto real, (3) testar o template
`.setting` de fato dentro do Fusion, (4) decidir sobre o tutorial
guiado e o comando de voz → timeline (ainda não implementado, só
desenhado).

---

## Fase 1 — PowerCut (Electron + motor Python, integrado ao DaVinci Resolve)

### Infraestrutura base
- ✅ Interface Electron (5 telas: Home, Wizard scope, Config/Review,
  Processo, Captions) com IPC real via `bridge.py` (JSON-RPC/stdio).
- ✅ Conexão com o Resolve (bug do env `RESOLVE_SCRIPT_API`/`LIB` corrigido).
- ✅ Tela de progresso separada da tela de config (pedido original da sessão).
- ✅ Cancelamento de análise retorna sozinho pra tela de config.
- 🟡 Dropdown de fonte real (bins do projeto) e escopo in/out
  (`GetMarkInOut`) — implementados, escopo in/out ainda não testado com
  marcação real feita à mão pelo usuário.
- 🟡 "Tempo economizado" ao vivo durante a análise, indicadores de etapa
  (✓/●/○) ligados ao progresso real — corrigidos no código, não
  reconferidos visualmente depois do fix (a reconferência foi
  interrompida pra não abortar uma análise real em andamento).
- ✅ Cleanup de processo órfão (`bridge.py` encerra com a janela).

### Motor de corte (herdado do HypeCut, validado no PowerCut)
- ✅ Pipeline completo (fetch → scoring → options → timelines) rodado
  de ponta a ponta contra projeto real, gerando 4 opções com
  pontuação/cor corretas, finalização criando timeline real no Resolve.
- 🟡 Sincronia com música (herdada do HypeCut) — não retestada
  explicitamente dentro do PowerCut ainda.
- 🟡 Geração de legendas (Captions) — não testada ainda no PowerCut.

### Features novas desta fase de expansão
- 🟡 **Ritmo de Referência** (MVP) — usuário aponta um vídeo já editado,
  o app extrai o perfil de ritmo (`reference_analysis.py`) e gera uma
  opção de corte extra que imita esse ritmo com o material do usuário.
  Implementado, testes unitários passando, **aguardando teste manual**.
  Limitação conhecida: pode reaproveitar o mesmo clipe mais de uma vez
  se o material for curto.
- 🟡 **Organizador de Mídia** — nova aba que vasculha o projeto, sugere
  estrutura de bins por data/câmera/resolução, e só reorganiza após
  aprovação explícita (preview e apply são passos IPC separados).
  Implementado, testes unitários passando, **aguardando teste manual**
  (o usuário decidiu testar isso com calma, sem pressa).
- 🔵 **Comando de voz → timeline** ("a mágica da edição") — usuário fala
  um comando único descrevendo múltiplos atos (ex: intro caótica,
  bloco contido, transição só de áudio, entrada de fala, fechamento no
  clímax), o app transcreve localmente (Whisper), interpreta por
  **dicionário de padrões** (sem LLM/nuvem — decisão tomada pela
  confiabilidade offline), e gera a timeline seguindo esse roteiro.
  - ✅ Decisão de arquitetura tomada: 100% local, sem IA generativa.
  - ✅ Pesquisa + desenho concluídos
    (`docs/research/voz-para-timeline-dicionario-padroes.md`, commit
    `5ef92f2`): Regex resolve sozinho (sem precisar de `spacy`),
    dicionário de ASL por sensação (frenético 0.5-1.2s / rápido
    1.5-2.5s / moderado 3-5s / lento 6-10s), gramática de segmentação
    por conectores ("depois"/"em seguida"/"por último"), clímax mapeado
    pro `overall_score` já existente, e schema JSON de `acts` validado
    contra o comando de exemplo do usuário.
  - Ainda faltam pra virar 🟡: implementar o parser em Python (dado o
    desenho já aprovado), captura de áudio + Whisper local no Electron,
    extensão do motor de seleção de segmentos pra trabalhar por "atos"
    (hoje `rhythm_matching.py` só lida com um ritmo global único, não
    uma sequência de blocos com regras diferentes cada um), suporte a
    inserir trecho "só áudio, vídeo vazio" na timeline via API do
    Resolve, e UI do terceiro botão/modo.
- 🔵 **Redesenho visual premium** — liberdade total, inclusive paleta
  nova (decisão do usuário: não precisa manter grafite/azul se ficar
  melhor). Pesquisa inicial feita (`referencias-visuais-ui.md`, Linear/
  Arc/Raycast/Framer). Pesquisa ampliada + protótipo isolado de UMA tela
  (Config/Review) — **em andamento**, referências mais próximas do
  domínio (CapCut Pro, Descript, RunwayML, Motion) e kits Figma
  Community com licença aberta. Só aplica nas 5 telas de verdade depois
  de aprovação do protótipo.
  - Componentes específicos escolhidos pelo usuário no
    [Uiverse.io](https://uiverse.io) (catálogo MIT, 7.418+ elementos,
    export HTML/CSS/Tailwind/React/Figma) sendo testados pontualmente
    no protótipo antes de aplicar em tudo — ex: toggle
    "nasty-moth-15" (MuhammadHasann) em teste.
  - Segunda linha visual em avaliação, como experimento paralelo/
    comparativo (não substitui o protótipo Config ainda): **neumorfismo**
    (formas extrudadas do próprio fundo via sombra dupla clara/escura —
    ref: hype4.academy/articles/design/neumorphism-in-user-interfaces,
    gerador: neumorphism.io) aplicado só em elementos decorativos/
    logotipo da Home (tipo o wordmark "Galaxy" mostrado como
    referência), com os botões de ação mantendo contraste alto — o
    próprio artigo de referência avisa que neumorfismo em botões reais
    tem problema de acessibilidade (contraste baixo, estado
    "pressionado" pouco perceptível), então não deve ser aplicado nos
    controles funcionais, só em superfícies decorativas.
- ⚪ **Tutorial guiado de primeiro contato** — tour com balões (retângulo
  de cantos arredondados + seta/linha saindo do botão) explicando cada
  função/botão principal, com opções "Pular" e "Não mostrar novamente"
  (persistido localmente). Ideia: usar uma biblioteca leve open source
  já pronta pra isso (ex: driver.js, shepherd.js, intro.js — todas MIT,
  leves, sem dependência pesada) em vez de reinventar, ligada aos IDs
  dos elementos reais (sobrevive ao redesenho visual, já que os IDs não
  mudam, só o estilo). Fila, aguardando o redesenho visual terminar
  primeiro pra não construir o tour em cima de um layout que ainda vai
  mudar.
- ⚪ **Animação "blur flip" de texto** (ref:
  [Container Text Flip da Aceternity UI](https://ui.aceternity.com/components/container-text-flip)
  — texto cicla entre palavras com blur+fade, ~700ms, largura do
  container acompanha). Duas partes:
  1. Reimplementar o padrão em CSS/JS puro (o componente original é
     React/Framer Motion, não dá pra importar direto — só a técnica) e
     aplicar em textos dinâmicos da interface que mudam com interação
     do usuário.
  2. Estilo de legenda próprio usando esse mesmo padrão visual — nome
     de trabalho tipo "Legenda Blur"/"Delay Caption" — em duas frentes:
     (a) disponível como opção de estilo dentro da própria função de
     legendas do PowerCut; (b) gerado como **arquivo de template
     Text+/Fusion instalável separadamente** na biblioteca de títulos
     do Resolve, pra usar fora do PowerCut também. Aproveitar a
     pesquisa já feita sobre sintaxe de macro `.setting`
     (`mitkunz/resolve_macros`, catalogado em
     `repos-referencia-fusion-efeitos-texto.md`).
- ⚪ **Wordmark "PowerCut" com gradiente animado** — efeito de texto com
  gradiente clipado (`background-clip: text`), duas variantes:
  1. **"Tributo DaVinci"**: gradiente com tons RGB (vermelho/verde/azul)
     evocando o logo do DaVinci Resolve, que representa as três cores
     aditivas do vídeo — homenagem estilística, não reprodução exata da
     marca (Blackmagic não publica hex oficial do logo). Transição suave
     entre as cores, com animação sutil (gradiente se movendo).
  2. **"Paleta do projeto"**: gradiente laranja (cor nova, não existe
     ainda no projeto) + azul escuro `#0643b1` + azul claro `#5ec6ff`
     (esses dois já são da nossa marca).

### Pesquisa de referência (concluída, sem código ainda)
- ✅ Catálogo de repos Fusion/efeitos/texto (`docs/research/repos-referencia-fusion-efeitos-texto.md`).
- ✅ Catálogo de plugins open source do mercado de edição
  (`docs/research/plugins-open-source-mercado-edicao.md`) — com
  avaliação de viabilidade técnica por item.
- Ambos enriquecidos com "situações comuns de aplicar" por item.

### Critério de saída da Fase 1
Todas as features marcadas 🟡 acima precisam virar ✅ (testadas
manualmente pelo usuário contra projeto real) e o comando de voz (🔵)
precisa estar implementado e validado, **antes** de empacotar (.dmg) ou
começar a Fase 2.

---

## Fase 2 — Port pro Premiere Pro (planejado, não iniciado)

Decisão registrada em conversa: **não é "adaptar o instalador"** — é um
segundo esforço real de integração, mas menor que migrar Tkinter→Electron
porque a parte mais difícil (motor de análise) é reaproveitável.

**Reaproveitável sem mudança** (Python puro, não depende do Resolve):
- Engines A/B/C de scoring, detecção de cena, MediaPipe, detecção de
  batida, `rhythm_matching.py`, `reference_analysis.py`, o futuro parser
  de comando de voz.

**Precisa reescrever** (é editor-específico):
- `bridge.py`/`resolve_connector.py` — toda a camada que fala com o
  Resolve via `DaVinciResolveScript` (Python/Lua). O Premiere usa
  **UXP/CEP** (extensões em JavaScript, modelo de objetos diferente:
  Sequence/TrackItem/ProjectItem em vez de Timeline/MediaPoolItem).
- Empacotamento/instalação — não é `.dmg`, é pacote de extensão
  (`.zxp`/UXP) instalado via ferramenta própria da Adobe.
- Organizador de Mídia — a lógica de agrupamento por metadata é
  reaproveitável, mas a chamada de API pra criar bins/mover clipes
  precisa ser reescrita pro modelo de objetos do Premiere.

**Premiere Pro normal vs. Beta**: mesma API de extensão na maior parte
dos casos — não deve duplicar o esforço, só exigir ajustes pontuais.

**Quando começar**: só depois que TODA a Fase 1 estiver ✅ validada.
Quando chegar a hora: levantar as referências/repositórios específicos
de scripting UXP/CEP pro Premiere (tarefa de pesquisa a ser mandada pro
Antigravity nesse momento, não antes).
