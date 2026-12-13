# Comando de Voz para Timeline: Dicionário e Gramática de Padrões

Este documento delineia a base conceitual e as regras de *parsing* para a funcionalidade de transformação de comandos de voz em estrutura de edição ("Voice to Timeline"). Como o processamento será **100% local e baseado em regras** (sem LLMs pesados), definimos uma gramática sequencial robusta que extrai os componentes lógicos de um parágrafo falado.

## 1. Pesquisa e Referências

### Projetos Open Source e Ecossistema
- **Descript & Auto-Editor**: Descript inaugurou a "edição por texto", mas foca em *deletar* palavras. Ferramentas open source como `auto-editor` cortam silenciosamente baseados em áudio. A nossa abordagem (comando estrutural) é mais rara no mercado *open source*, sendo hoje abordada apenas por ferramentas proprietárias conectadas a LLMs (ex: inVideo AI). 
- **Spacy vs Regex**: A biblioteca `spacy` (com o modelo `pt_core_news_sm`) é excelente para extrair entidades e dependências gramaticais, mas é *overkill* (~15-20MB de modelo e overhead de inicialização) se os comandos seguirem padrões bem estruturados. Para extrair duração ("cinco segundos", "meio segundo") e conectores ("depois", "e aí"), **Expressões Regulares (Regex) complexas são suficientes** e ordens de magnitude mais rápidas para uma feature desktop interativa. Se a complexidade da fala no mundo real se provar muito alta, `spacy` entra como fallback.

### Convenções de Ritmo e Pacing (Average Shot Length - ASL)
Fóruns de edição (como r/editors e documentação do Premiere/Resolve) categorizam o ritmo principalmente pelo ASL (Average Shot Length).
- **Frenético/Caótico**: Cortes a cada 0.3s - 1.2s. Usado para urgência, desorientação, energia extrema.
- **Rápido/Ágil**: Cortes a cada 1.5s - 2.5s. Padrão atual para retenção em Reels/TikTok.
- **Moderado/Contido**: Cortes a cada 3s - 5s. Fluxo natural de documentários e entrevistas.
- **Lento/Suave**: Cortes maiores que 6s. Usado para respiro, foco em diálogos densos, ou estética cinemática/reflexiva.

### Convenções de Clímax
O "clímax" visual geralmente ocorre em dois lugares:
- No final do primeiro terço (a "virada" ou introdução do conflito principal).
- No momento exato antes da conclusão.
Como o PowerCut já avalia o `overall_score` (combinação de nitidez, movimento, detecção de face), mapear a palavra "clímax" para "segmento(s) com o maior `overall_score`" é a abordagem matematicamente mais precisa para encontrar a melhor imagem do banco.

---

## 2. Dicionário de Padrões (Palavras-Chave → ASL)

A tabela abaixo rege como interpretaremos as palavras faladas e qual a meta de duração (*target ASL*) para o motor de busca:

| Sensação / Ritmo | Palavras-chave / Sinônimos (Regex Roots) | Target ASL (Range sugerido) |
| :--- | :--- | :--- |
| **Frenético** | `frenétic`, `caótic`, `insan`, `muito rápid`, `explosiv` | 0.5s - 1.2s |
| **Rápido** | `rápid`, `ágil`, `acelerad`, `dinâmic` | 1.5s - 2.5s |
| **Moderado** | `moderad`, `contid`, `consistent`, `normal`, `padrão` | 3.0s - 5.0s |
| **Lento** | `lent`, `tranquil`, `suav`, `calm`, `respir` | 6.0s - 10.0s |

---

## 3. Gramática de Segmentação do Comando

Dado o escopo (comando contínuo único) e a ausência de um LLM, o texto transcrito pelo Whisper será processado através de um *pipeline* de Regex e Tokenização Sequencial:

### Passo A: Quebra em "Atos" (Split)
O texto inteiro é quebrado em blocos sequenciais (Atos) usando delimitadores.
**Delimitadores de Tempo/Sequência:**
- `depois`, `em seguida`, `logo após`, `por último`, `e por fim`, `para terminar`, `então`, `aí`.
- *Fallback*: Pontos finais e vírgulas (se o contexto logo a seguir indicar uma métrica de tempo, ex: ", 5 segundos de...").

### Passo B: Extração de Atributos por Ato (Parse)
Para cada string resultante (Ato), rodamos matchers independentes:

1. **Duração**: Busca por `(\d+|um|dois|três|quatro|cinco|...|quinze|vinte) (a|até|e)? (\d+|um|dois...)? (segundo|minuto)`.
   *Se "15 segundos" for encontrado, `duration_sec = 15`.*
2. **Ritmo (Pace)**: Verifica a presença das *Regex Roots* da tabela acima.
   *Se "frenético" for encontrado, `pace = "frenetic"`.*
3. **Áudio / Tela Vazia (B-Roll mudo)**:
   *Keywords:* `só com áudio`, `só áudio`, `tela vazia`, `espaço vazio`, `tela preta`.
   *Ação:* Define `audio_only = true`.
4. **Fala / Discurso (A-Roll)**:
   *Keywords:* `fala`, `discurso`, `depoimento`, `entrevista`, `pessoa falando`.
   *Ação:* Define `needs_speech = true`. (Vai priorizar segmentos com detecção de áudio de voz ou frames contendo rostos frontais estáticos).
5. **Clímax**:
   *Keywords:* `clímax`, `ápice`, `melhor parte`, `melhor imagem`.
   *Ação:* Define `use_climax = true`. (Forçará a escolha do `ScoredSegment` de maior pontuação geral).

---

## 4. Schema JSON (Saída do Parser)

O resultado final desse pipeline será um JSON determinístico que servirá como um "Script de Receita" para a fase 3 do motor de edição (`generate_options` do `bridge.py`).

**Exemplo de Comando:**
> *"quero 5 a 10 segundos de música batida frenética mostrando cena caótica do evento, depois mais 15 segundos de ritmo contido, uma transição de 2 segundos só com áudio e tela vazia, depois a fala do vídeo, e por último volta pro clímax num ritmo mais suave"*

**Saída JSON Estruturada:**
```json
{
  "acts": [
    {
      "order": 1,
      "duration_sec_range": [5, 10],
      "pace": "frenetic",
      "audio_only": false,
      "needs_speech": false,
      "use_climax": false
    },
    {
      "order": 2,
      "duration_sec_range": [15, 15],
      "pace": "moderate",
      "audio_only": false,
      "needs_speech": false,
      "use_climax": false
    },
    {
      "order": 3,
      "duration_sec_range": [2, 2],
      "pace": null,
      "audio_only": true,
      "needs_speech": false,
      "use_climax": false
    },
    {
      "order": 4,
      "duration_sec_range": null,
      "pace": null,
      "audio_only": false,
      "needs_speech": true,
      "use_climax": false
    },
    {
      "order": 5,
      "duration_sec_range": null,
      "pace": "slow",
      "audio_only": false,
      "needs_speech": false,
      "use_climax": true
    }
  ]
}
```
