# Referências Open Source: Fusion, Efeitos e Texto

Este documento serve como catálogo de referências de código, padrões de API e implementações open source para auxiliar na construção das próximas features do PowerCut (integração avançada com Fusion, efeitos programáticos, e títulos animados).

*Nota: Estes repositórios são apenas para estudo de técnicas e APIs; nenhum código deve ser copiado diretamente sem revisão e aprovação de arquitetura.*

---

## 1. DaVinci Resolve Scripting / API (Python e Lua)
Ferramentas que facilitam o uso da API oficial (muitas vezes documentada apenas num arquivo de texto bruto).

*   **[PyDavinci](https://github.com/pedrolabonia/pydavinci)**
    *   **Licença:** MIT
    *   **Descrição:** Um wrapper "opinativo" que torna a API do DaVinci Resolve muito mais amigável para Python, oferecendo autocompletar e type hints.
    *   **Relevância:** Ótimo para entender como abstrair chamadas nativas pesadas (`Get()`, `Set()`) em propriedades Python limpas e orientadas a objeto. Pode inspirar o design das classes internas do `bridge.py`.
    *   **Situações comuns de aplicar:**
        - Criar um script para renomear dezenas de clipes na timeline de forma estruturada.
        - Automatizar a exportação de todas as timelines do projeto de uma só vez para pastas específicas.

*   **[fusionscript-stubs](https://github.com/czukowski/fusionscript-stubs)**
    *   **Licença:** MIT
    *   **Descrição:** Type hints e stubs para as APIs nativas do Resolve e Fusion, permitindo autocompletar em IDEs.
    *   **Relevância:** Crucial para debugar a API sem precisar de wrappers pesados; documenta métodos ocultos.
    *   **Situações comuns de aplicar:**
        - Escrever um macro complexo no VS Code sem ficar "cego", aproveitando o autocompletar.
        - Validar se um método da API (ex: `GetMarkInOut()`) mudou de nome entre versões do DaVinci.

*   **[X-Raym/DaVinci-Resolve-Scripts](https://github.com/X-Raym/DaVinci-Resolve-Scripts)**
    *   **Licença:** MIT/GPL (variado)
    *   **Descrição:** Coleção massiva de scripts úteis e curados da comunidade em Python e Lua.
    *   **Relevância:** Fonte riquíssima para ver como automatizar manipulações da timeline, marcadores e media pool em projetos reais.
    *   **Situações comuns de aplicar:**
        - Um editor de podcast quer deletar automaticamente os gaps de vídeo na timeline.
        - Um produtor precisa de um atalho para criar marcadores em todos os clipes que falharam no áudio.

---

## 2. Fusion (composições, macros, templates)
Como criar, manipular e organizar gráficos gerados procedimentalmente no DaVinci.

*   **[Awesome DaVinci Resolve](https://github.com/Greenysmac/awesome-davinci-resolve)**
    *   **Licença:** N/A (Curadoria)
    *   **Descrição:** Repositório agregador que compila as melhores ferramentas, plugins e macros para Fusion.
    *   **Relevância:** O melhor ponto de partida para encontrar macros já resolvidos pela comunidade.
    *   **Situações comuns de aplicar:**
        - Um editor procura um gerador de luz volumétrica "free" pra um clipe de música.
        - Achar ferramentas da comunidade que organizem nós automaticamente num projeto complexo.

*   **[aturtur/fusion-scripts](https://github.com/aturtur/fusion-scripts)**
    *   **Licença:** MIT
    *   **Descrição:** Ferramentas e scripts nativos para uso dentro da aba Fusion (alinhamento de nós, snapshots).
    *   **Relevância:** Ensina a manipular a árvore de nós (Node Graph) do Fusion via scripting. Ideal para quando precisarmos plugar efeitos em nós via `bridge.py`.
    *   **Situações comuns de aplicar:**
        - Um vfx artist com uma árvore de 50 nós precisa reordená-los geometricamente para não se perder.
        - Salvar estados intermediários (snapshots) de uma composição para comparar antes/depois sem perder a timeline.

*   **[mitkunz/resolve_macros](https://github.com/mitkunz/resolve_macros)**
    *   **Licença:** MIT
    *   **Descrição:** Coleção focada puramente em macros `.setting`.
    *   **Relevância:** Serve como base de estudo sobre a sintaxe do arquivo `.setting` para geração de macros procedimentais.
    *   **Situações comuns de aplicar:**
        - Aplicar um efeito de "edge-extended lens blur" num título arrastando apenas 1 ícone no Fusion.
        - Fazer separação de frequências (retoque de pele) de forma instantânea sem reconstruir a árvore do zero.

---

## 3. Efeitos visuais / transições programáticas
Repositórios que lidam com frame arrays, filtros e transições via código (geralmente fora do ecossistema Resolve, mas valem pelo algoritmo).

*   **[Movis](https://github.com/rezoo/movis)**
    *   **Licença:** MIT
    *   **Descrição:** Um motor de edição de vídeo em Python moderno e focado em composições complexas, com sub-pixel precision e blending modes (Photoshop-style).
    *   **Relevância:** Se o PowerCut precisar gerar proxies ou preview de efeitos (glitch, transitions) por conta própria antes de mandar pro Resolve, a arquitetura de camadas do Movis é a referência atual.
    *   **Situações comuns de aplicar:**
        - Gerar motion graphics baseados em dados (ex: placar de jogo animado que lê de um JSON).
        - Automatizar 100 vídeos de stories para Instagram fundindo um vídeo base com diferentes textos sobrepostos de forma elegante.

*   **[PyFX](https://github.com/harmsm/pyfx)**
    *   **Licença:** MIT
    *   **Descrição:** Biblioteca para adicionar efeitos visuais com suporte a tempo (keyframes, camera shake, color shifts) num pipeline estilo nó.
    *   **Relevância:** Ótimo algoritmo de "waypoints" para desenhar transições programáticas (matemática das curvas de easing e distorção visual).
    *   **Situações comuns de aplicar:**
        - Injetar uma "tremida de câmera" falsa (camera shake) de forma procedural no momento de um impacto no vídeo.
        - Fazer um color shift em rampa (animação de RGB) para imitar falha de VHS sem precisar de plugins.

---

## 4. Texto e títulos animados (Kinetic Typography)

*   **[Remotion](https://github.com/remotion-dev/remotion)**
    *   **Licença:** Remotion License (grátis pra Open Source/Uso pessoal)
    *   **Descrição:** Framework em React para gerar vídeos (Web/JS).
    *   **Relevância:** Apesar de ser JS, é a referência máxima hoje em dia de "Video as Code" para cinética de textos. A forma como eles encadeiam animações em componentes pode influenciar a forma como modelamos os JSONs de estilos de legendas.
    *   **Situações comuns de aplicar:**
        - Renderizar automaticamente 500 variações de um anúncio de marketing mudando só os letreiros com base numa planilha.
        - Programar um lower-third interativo no qual a largura da caixa de texto reage elasticamente ao número de letras do nome do convidado.

*   **[Manim](https://github.com/3b1b/manim)**
    *   **Licença:** MIT
    *   **Descrição:** Motor de animações matemáticas (popularizado pelo 3Blue1Brown) focado na renderização precisa de vetores.
    *   **Relevância:** Implementação pura em Python de text animation e vector tweens. Se precisarmos renderizar transparências (alphas) com textos dinâmicos (ex: presets text-heavy), a estrutura de "cena" do Manim é instrutiva.
    *   **Situações comuns de aplicar:**
        - Um criador de conteúdo educacional precisa animar uma fórmula crescendo e diminuindo no quadro sem desenhar frame a frame.
        - Fazer textos que se metamorfoseiam um no outro (morphing vetorial de fontes) para um estilo hiper-técnico ou infográfico.

---

## 5. Detecção/scoring de vídeo e auto-cut
Para comparar com os algoritmos que o HypeCut já usa internamente.

*   **[PySceneDetect](https://github.com/Breakthrough/PySceneDetect)**
    *   **Licença:** BSD 2-Clause
    *   **Descrição:** A biblioteca padrão-ouro open source em detecção de cortes por análise de conteúdo visual.
    *   **Relevância:** Comparar com a nossa rotina `detect_scenes`. O PySceneDetect é robusto contra cross-fades e cuts suaves, e altamente customizável.
    *   **Situações comuns de aplicar:**
        - Um editor tem um filme longo sem a EDL original e precisa picar o arquivo .mp4 inteiro em takes nas trocas de câmera exatas.
        - Ignorar automaticamente cenas inteiras escuras de uma filmagem de câmera de segurança (usando thresholds customizados).

*   **[Auto-Editor](https://github.com/WyattBlue/auto-editor)**
    *   **Licença:** Unlicense
    *   **Descrição:** CLI tool de edição automática que apara silêncios.
    *   **Relevância:** O modo como ele exporta timelines de volta para o DaVinci Resolve via arquivo de timeline (XML/FCPXML) é o fluxo perfeito se o `bridge.py` não conseguir interagir via API ao vivo em alguma versão futura do Resolve.
    *   **Situações comuns de aplicar:**
        - Um youtuber de podcast quer cortar todas as pausas de respiração e silêncios de uma entrevista de 2h num clique.
        - Fazer uma "primeira passada" brutal no áudio para mandar a XML enxuta pro Premiere sem ter perdido horas no teclado.

*   **[AutoCut](https://github.com/unkownpr/auto_edit_video)**
    *   **Licença:** GPL-3.0
    *   **Descrição:** Ferramenta GUI que faz auto-cut (via Whisper) e edição.
    *   **Relevância:** Boa referência para a estrutura de integração UI + ffmpeg em background.
    *   **Situações comuns de aplicar:**
        - Um vlogger que precisa cortar os erros de fala baseado na transcrição (cortar apenas frases com "er", "hum" ou palavrões usando a IA do Whisper).
        - Gerar rough-cuts de uma aula focado no texto ao invés do visual, direto por uma interface fácil.
